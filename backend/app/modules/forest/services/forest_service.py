import json

from fastapi import HTTPException, status
from geoalchemy2.functions import ST_Contains, ST_SetSRID, ST_MakePoint
from geoalchemy2.shape import to_shape, from_shape
from shapely import from_geojson
from shapely.geometry import Point, mapping
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.forest.models import Forest
from app.modules.forest.schemas import ForestCreate, ForestUpdate, ForestResponse


def _geojson_to_wkb(geojson: dict):
    # Convert GeoJSON geometry dict → PostGIS WKB. Auto-wraps Polygon in MultiPolygon
    if geojson["type"] == "Polygon":
        geojson = {"type": "MultiPolygon", "coordinates": [geojson["coordinates"]]}
    elif geojson["type"] != "MultiPolygon":
        raise ValueError(f"Expected Polygon or MultiPolygon, got {geojson['type']}")
    geom = from_geojson(json.dumps(geojson))
    return from_shape(geom, srid=4326)


def _wkb_to_geojson(wkb) -> dict | None:
    if wkb is None:
        return None
    return mapping(to_shape(wkb))


def _to_response(forest: Forest) -> ForestResponse:
    center_lat, center_lng = None, None
    if forest.center_point is not None:
        point = to_shape(forest.center_point)
        if isinstance(point, Point):
            center_lng, center_lat = point.x, point.y
        else:
            raise ValueError(f"Warning: Expected Point geometry, got {type(point).__name__}")
    return ForestResponse(
        id=forest.id,
        name=forest.name,
        region=forest.region,
        description=forest.description,
        area_hectares=forest.area_hectars,
        center_lat=center_lat,
        center_lng=center_lng,
        boundary_geojson=_wkb_to_geojson(forest.boundary),
        created_at=forest.created_at,
        updated_at=forest.updated_at,
    )


async def create_forest(data: ForestCreate, db: AsyncSession) -> ForestResponse:
    existing = await db.execute(select(Forest).where(Forest.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Forest name already exists")
    forest = Forest(name=data.name, region=data.region, description=data.description)

    if data.boundary_geojson:
        forest.boundary = _geojson_to_wkb(data.boundary_geojson)
        db.add(forest)
        await db.flush()
        area_result = await db.execute(
            text("SELECT ST_Area(boundary::geography) / 10000 FROM forests WHERE id = :id"), {"id": forest.id}
        )
        forest.area_hectars = area_result.scalar()

    if data.center_lat is not None and data.center_lng is not None:
        forest.center_point = from_shape(Point(data.center_lng, data.center_lat), srid=4326)

    db.add(forest)
    await db.commit()
    await db.refresh(forest)
    return _to_response(forest)


async def get_forest(forest_id: int, db: AsyncSession) -> ForestResponse:
    result = await db.execute(select(Forest).where(Forest.id == forest_id))
    forest = result.scalar_one_or_none()
    if not forest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Forest Not Found")
    return _to_response(forest)


async def update_forest(forest_id: int, data: ForestUpdate, db: AsyncSession) -> ForestResponse:
    result = await db.execute(select(Forest).where(Forest.id == forest_id))
    forest = result.scalar_one_or_none()
    if not forest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Forest Not Found")

    # On utilise model_fields_set (et non "is not None") pour savoir quels champs
    # ont été réellement envoyés dans la requête. Avec un simple "is not None",
    # il est impossible de distinguer "le champ n'a pas été envoyé" de "le champ
    # a été envoyé avec la valeur null" (ex : vider la description) : les deux
    # valent None côté Python, et le champ n'était alors jamais effacé en base.
    fields_sent = data.model_fields_set

    if "name" in fields_sent and data.name is not None:
        forest.name = data.name
    if "region" in fields_sent:
        forest.region = data.region
    if "description" in fields_sent:
        forest.description = data.description
    if "boundary_geojson" in fields_sent and data.boundary_geojson is not None:
        forest.boundary = _geojson_to_wkb(data.boundary_geojson)
        await db.flush()
        area_result = await db.execute(
            text("SELECT ST_Area(boundary::geography) / 10000 FROM forests WHERE id = :id"), {"id": forest.id}
        )
        forest.area_hectars = area_result.scalar()
    if "center_lat" in fields_sent and "center_lng" in fields_sent \
            and data.center_lat is not None and data.center_lng is not None:
        forest.center_point = from_shape(Point(data.center_lng, data.center_lat), srid=4326)

    await db.commit()
    await db.refresh(forest)
    return _to_response(forest)


async def delete_forest(forest_id: int, db: AsyncSession):
    result = await db.execute(select(Forest).where(Forest.id == forest_id))
    forest = result.scalar_one_or_none()
    if not forest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Forest Not Found")
    await db.delete(forest)
    await db.commit()


async def get_forests(db: AsyncSession) -> list[ForestResponse]:
    result = await db.execute(select(Forest))
    return [_to_response(f) for f in result.scalars().all()]


async def get_forests_by_ids(ids: list[int], db: AsyncSession) -> list[ForestResponse]:
    """Return only the forests whose IDs are in `ids`."""
    if not ids:
        return []
    result = await db.execute(select(Forest).where(Forest.id.in_(ids)))
    return [_to_response(f) for f in result.scalars().all()]


async def find_forest_by_point(lat: float, lng: float, db: AsyncSession) -> Forest | None:
    point = ST_SetSRID(ST_MakePoint(lng, lat), 4326)
    result = await db.execute(select(Forest).where(ST_Contains(Forest.boundary, point)))
    return result.scalars().first()
import 'dart:io';
import 'dart:typed_data';
import 'package:dio/dio.dart';
import 'package:flutter_app/core/api/api_client.dart';
import 'package:flutter_app/features/incidents/models/incident_model.dart';

class IncidentRepository {
  final Dio _dio = ApiClient.instance.dio;

  Future<IncidentModel> createIncident({
    required String category,
    required String description,
    double? latitude,
    double? longitude,
    int? forestId,
    bool isCritical = false,
    File? imageFile,
    Uint8List? imageBytes,
    String? imageFileName,
  }) async {
    // On native platforms the picked photo arrives as a File; on web
    // (where dart:io File isn't backed by a real filesystem) it arrives
    // as raw bytes instead. Build the multipart part from whichever one
    // is actually present.
    MultipartFile? imagePart;
    if (imageBytes != null) {
      imagePart = MultipartFile.fromBytes(
        imageBytes,
        filename: imageFileName ?? 'report.jpg',
      );
    } else if (imageFile != null) {
      imagePart = await MultipartFile.fromFile(
        imageFile.path,
        // Windows utilise « \\ » comme séparateur, Android/iOS « / ».
        filename: imageFile.path.split(RegExp(r'[\\/]')).last,
      );
    }

    // La photo est obligatoire (le backend la refuse aussi sans photo).
    if (imagePart == null) {
      throw Exception('La photo est obligatoire');
    }

    final formData = FormData.fromMap({
      'category': category,
      'description': description,
      'is_critical': isCritical.toString(),
      if (latitude != null) 'latitude': latitude.toString(),
      if (longitude != null) 'longitude': longitude.toString(),
      if (forestId != null) 'forest_id': forestId.toString(),
      'image': imagePart,
    });
    try {
      final resp = await _dio.post(
        '/api/incidents',
        data: formData,
        options: Options(
          contentType: 'multipart/form-data',
          // L'envoi d'une photo peut dépasser les 10 s de connectTimeout/15 s
          // de receiveTimeout par défaut sur une connexion lente.
          sendTimeout: const Duration(seconds: 60),
          receiveTimeout: const Duration(seconds: 60),
        ),
      );
      return IncidentModel.fromJson(resp.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw Exception(_extractDetail(e, 'Failed to create incident'));
    }
  }

  /// FastAPI renvoie `detail` soit en String (HTTPException), soit en liste
  /// d'objets (erreur de validation 422). On renvoie toujours un texte lisible.
  String _extractDetail(DioException e, String fallback) {
    final data = e.response?.data;
    if (data is Map) {
      final detail = data['detail'];
      if (detail is String) return detail;
      if (detail is List && detail.isNotEmpty) {
        final first = detail.first;
        if (first is Map && first['msg'] is String) {
          return first['msg'] as String;
        }
      }
    }
    return fallback;
  }

  Future<List<IncidentModel>> getMyIncidents() async {
    try {
      final resp = await _dio.get('/api/incidents/mine');
      return (resp.data as List)
          .map((j) => IncidentModel.fromJson(j as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw Exception(
        e.response?.data?['detail'] ?? 'Failed to load incidents',
      );
    }
  }
}

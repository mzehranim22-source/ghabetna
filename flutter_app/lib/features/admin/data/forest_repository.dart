import 'package:dio/dio.dart';
import 'package:flutter_app/core/api/api_client.dart';
import 'package:flutter_app/features/admin/models/forest_model.dart';

class ForestRepository {
  final Dio _dio = ApiClient.instance.dio;

  // ── Forests ──────────────────────────────────────────────────────────────
  Future<List<ForestModel>> getForests() async {
    final r = await _dio.get('/api/forests');
    return (r.data as List).map((e) => ForestModel.fromJson(e)).toList();
  }

  Future<ForestModel> getForest(int id) async {
    final r = await _dio.get('/api/forests/$id');
    return ForestModel.fromJson(r.data);
  }

  Future<ForestModel> createForest(Map<String, dynamic> body) async {
    try {
      final r = await _dio.post('/api/forests', data: body);
      return ForestModel.fromJson(r.data);
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  Future<ForestModel> updateForest(int id, Map<String, dynamic> body) async {
    try {
      final r = await _dio.put('/api/forests/$id', data: body);
      return ForestModel.fromJson(r.data);
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  Future<void> deleteForest(int id) async {
    try {
      await _dio.delete('/api/forests/$id');
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  // ── Error parsing ─────────────────────────────────────────────────────────

  Exception _parseError(DioException e) {
    final status = e.response?.statusCode;
    final data = e.response?.data;
    // Guard: only index into data when it is actually a Map (body might be a
    // plain String or null for network-level errors, which would crash with []).
    final detail = (data is Map) ? data['detail']?.toString() : null;

    if (status == 404) return Exception(detail ?? 'Ressource introuvable.');
    if (status == 422) {
      return Exception(
        detail ?? 'Données invalides. Vérifiez les champs saisis.',
      );
    }
    if (detail != null) return Exception(detail);
    return Exception(
      'Une erreur inattendue s\'est produite (${status ?? 'réseau'}).',
    );
  }
}

import 'package:dio/dio.dart';
import 'package:flutter_app/core/api/api_client.dart';
import 'package:flutter_app/features/admin/models/user_model.dart';

/// Repository des affectations, aligné sur les routes backend
/// `app/modules/auth/routers/assignment_router.py` :
///
///   POST   /api/assignments/agents/{user_id}                 { forest_id }
///   DELETE /api/assignments/agents/{user_id}
///   GET    /api/assignments/forests/{forest_id}/agents
///   POST   /api/assignments/supervisors/{user_id}             { forest_id }
///   DELETE /api/assignments/supervisors/{user_id}/forests/{forest_id}
///   DELETE /api/assignments/supervisors/{user_id}/all
///   GET    /api/assignments/supervisors/{user_id}
class AssignmentRepository {
  final Dio _dio = ApiClient.instance.dio;

  // ── Agent ↔ Forêt (une seule forêt à la fois) ───────────────────────────

  Future<void> assignAgentToForest(int userId, int forestId) async {
    try {
      await _dio.post(
        '/api/assignments/agents/$userId',
        data: {'forest_id': forestId},
      );
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  Future<void> unassignAgent(int userId) async {
    try {
      await _dio.delete('/api/assignments/agents/$userId');
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  Future<List<UserModel>> getAgentsForForest(int forestId) async {
    final r = await _dio.get('/api/assignments/forests/$forestId/agents');
    return (r.data as List).map((e) => UserModel.fromJson(e)).toList();
  }

  // ── Superviseur ↔ Forêts (plusieurs forêts possibles) ───────────────────

  Future<void> assignSupervisorToForest(int userId, int forestId) async {
    try {
      await _dio.post(
        '/api/assignments/supervisors/$userId',
        data: {'forest_id': forestId},
      );
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  /// Retire une forêt précise de la liste du superviseur.
  Future<void> unassignSupervisorFromForest(int userId, int forestId) async {
    try {
      await _dio.delete(
        '/api/assignments/supervisors/$userId/forests/$forestId',
      );
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  /// Retire toutes les forêts d'un coup.
  Future<void> unassignSupervisorFromAll(int userId) async {
    try {
      await _dio.delete('/api/assignments/supervisors/$userId/all');
    } on DioException catch (e) {
      throw _parseError(e);
    }
  }

  Future<List<int>> getSupervisorForestIds(int userId) async {
    final resp = await _dio.get('/api/assignments/supervisors/$userId');
    return (resp.data['forest_ids'] as List).cast<int>();
  }

  // ── Error parsing ─────────────────────────────────────────────────────────

  Exception _parseError(DioException e) {
    final status = e.response?.statusCode;
    final data = e.response?.data;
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

import 'package:flutter_app/features/auth/providers/auth_provider.dart';
import 'package:flutter_app/features/auth/providers/user_session_provider.dart';
import 'package:flutter_app/features/admin/data/forest_repository.dart';
import 'package:flutter_app/features/admin/models/forest_model.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

final forestRepositoryProvider = Provider((_) => ForestRepository());

//Forests list
final forestsProvider = FutureProvider<List<ForestModel>>((ref) {
  ref.watch(userSessionProvider);
  final auth = ref.watch(authProvider);
  if (!auth.isAuthenticated) return [];

  return ref.watch(forestRepositoryProvider).getForests();
});

//Single forest
final forestProvider = FutureProvider.family<ForestModel, int>((ref, id) {
  ref.watch(userSessionProvider);
  final auth = ref.watch(authProvider);
  if (!auth.isAuthenticated) throw Exception('Not authenticated');
  return ref.watch(forestRepositoryProvider).getForest(id);
});

/// Forêts effectivement assignées au superviseur connecté (`user.forestIds`),
/// utilisées par exemple pour dessiner leurs limites sur la carte superviseur.
/// Remplace l'ancien `supervisorParcellesProvider` : il n'y a plus de notion
/// de parcelle, seulement les forêts dont le superviseur a la charge.
final supervisorForestsProvider = FutureProvider<List<ForestModel>>((
  ref,
) async {
  final forestIds = ref.watch(authProvider).user?.forestIds ?? const <int>[];
  if (forestIds.isEmpty) return [];
  final all = await ref.watch(forestsProvider.future);
  return all.where((f) => forestIds.contains(f.id)).toList();
});

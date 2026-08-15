import 'package:flutter/material.dart';
import 'package:flutter_app/core/extensions/context_ext.dart';
import 'package:flutter_app/core/theme/app_colors.dart';
import 'package:flutter_app/features/admin/models/forest_model.dart';
import 'package:flutter_app/features/admin/models/user_model.dart';
import 'package:flutter_app/features/admin/providers/assignment_provider.dart';
import 'package:flutter_app/features/admin/providers/forest_provider.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Dialogue d'affectation :
/// - Un agent (`agent_forestier`) est rattaché à UNE seule forêt à la fois
///   (colonne `users.forest_id` côté backend) → simple dropdown.
/// - Un superviseur (`superviseur`) peut être rattaché à PLUSIEURS forêts
///   (table `supervisor_forest_assignments`) → sélection multiple.
class AssignmentDialog extends ConsumerStatefulWidget {
  final UserModel user;
  const AssignmentDialog({super.key, required this.user});

  @override
  ConsumerState<AssignmentDialog> createState() => _AssignmentDialogState();
}

class _AssignmentDialogState extends ConsumerState<AssignmentDialog> {
  bool _loading = false;
  String? _error;

  // Supervisor state — multi-select set of forest IDs
  Set<int> _selectedForestIds = {};

  // Agent state — single forest id (null = pas de forêt assignée)
  int? _selectedForestId;

  bool get _isSupervisor => widget.user.roleName == 'superviseur';

  @override
  void initState() {
    super.initState();
    if (_isSupervisor) {
      _selectedForestIds = widget.user.forestIds.toSet();
    } else {
      _selectedForestId = widget.user.forestId;
    }
  }

  Future<void> _save() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final repo = ref.read(assignmentRepositoryProvider);
    try {
      if (_isSupervisor) {
        final current = widget.user.forestIds.toSet();
        final toAdd = _selectedForestIds.difference(current);
        final toRemove = current.difference(_selectedForestIds);
        for (final fid in toRemove) {
          await repo.unassignSupervisorFromForest(widget.user.id, fid);
        }
        for (final fid in toAdd) {
          await repo.assignSupervisorToForest(widget.user.id, fid);
        }
      } else {
        if (_selectedForestId == null) {
          await repo.unassignAgent(widget.user.id);
        } else {
          await repo.assignAgentToForest(widget.user.id, _selectedForestId!);
        }
      }
      if (mounted) Navigator.of(context).pop(true);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = context.l10n;
    final hasCurrentAssignment = _isSupervisor
        ? widget.user.forestIds.isNotEmpty
        : widget.user.forestId != null;

    return AlertDialog(
      title: Row(
        children: [
          const Icon(
            Icons.assessment_outlined,
            color: AppColors.primaryGreen,
            size: 22,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              l.assignmentOf(widget.user.fullName),
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
      content: SizedBox(
        width: 480,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _RoleChip(isSupervisor: _isSupervisor),
            const SizedBox(height: 16),

            if (hasCurrentAssignment) ...[
              _CurrentAssignmentBanner(
                isSupervisor: _isSupervisor,
                forestIds: _isSupervisor
                    ? widget.user.forestIds
                    : (widget.user.forestId != null
                          ? [widget.user.forestId!]
                          : const []),
              ),
              const SizedBox(height: 16),
            ],

            if (_isSupervisor)
              _ForestMultiSelector(
                selectedForestIds: _selectedForestIds,
                onChanged: (id, checked) => setState(() {
                  if (checked) {
                    _selectedForestIds.add(id);
                  } else {
                    _selectedForestIds.remove(id);
                  }
                }),
              )
            else
              _ForestSingleSelector(
                selectedForestId: _selectedForestId,
                onChanged: (v) => setState(() => _selectedForestId = v),
              ),

            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(
                _error!,
                style: const TextStyle(color: AppColors.danger, fontSize: 12),
              ),
            ],
          ],
        ),
      ),
      actionsAlignment: MainAxisAlignment.end,
      actions: [
        TextButton(
          onPressed: _loading ? null : () => Navigator.of(context).pop(false),
          child: Text(l.cancel),
        ),
        const SizedBox(width: 8),
        FilledButton(
          onPressed: _loading ? null : _save,
          child: _loading
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: Colors.white,
                  ),
                )
              : Text(l.save),
        ),
      ],
    );
  }
}

// ── Sub-widgets ───────────────────────────────────────────────────────────────

class _RoleChip extends StatelessWidget {
  final bool isSupervisor;
  const _RoleChip({required this.isSupervisor});

  @override
  Widget build(BuildContext context) {
    final l = context.l10n;
    final color = isSupervisor ? AppColors.warning : AppColors.primaryGreen;
    final label = isSupervisor ? l.supervisorToForest : l.agentToForest;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.4)),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: color,
          fontWeight: FontWeight.w600,
          fontSize: 12,
        ),
      ),
    );
  }
}

/// Affiche la ou les forêt(s) actuellement assignées (une seule pour un
/// agent, potentiellement plusieurs pour un superviseur).
class _CurrentAssignmentBanner extends ConsumerWidget {
  final bool isSupervisor;
  final List<int> forestIds;

  const _CurrentAssignmentBanner({
    required this.isSupervisor,
    required this.forestIds,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final forests = ref.watch(forestsProvider);
    String label = '—';

    if (forestIds.isNotEmpty) {
      label = forests.maybeWhen(
        data: (list) => forestIds
            .map((id) {
              return list
                  .firstWhere(
                    (f) => f.id == id,
                    orElse: () => ForestModel(
                      id: id,
                      name: '${l.forests} #$id',
                      createdAt: DateTime.now(),
                    ),
                  )
                  .name;
            })
            .join(', '),
        orElse: () => forestIds.map((id) => '${l.forests} #$id').join(', '),
      );
    }

    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: AppColors.info.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppColors.info.withValues(alpha: 0.3)),
      ),
      child: Row(
        children: [
          const Icon(
            Icons.info_outline_rounded,
            size: 16,
            color: AppColors.info,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              l.currentAssignment(label),
              style: const TextStyle(fontSize: 13, color: AppColors.info),
            ),
          ),
        ],
      ),
    );
  }
}

// Superviseur : sélection multiple de forêts (cases à cocher).
class _ForestMultiSelector extends ConsumerWidget {
  final Set<int> selectedForestIds;
  final void Function(int id, bool checked) onChanged;

  const _ForestMultiSelector({
    required this.selectedForestIds,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final forestsAsync = ref.watch(forestsProvider);
    return forestsAsync.when(
      loading: () => const LinearProgressIndicator(),
      error: (e, _) => Text(
        '${l.errorPrefix} $e',
        style: const TextStyle(color: AppColors.danger),
      ),
      data: (forests) => forests.isEmpty
          ? Text(
              l.noForestsRegistered,
              style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 13),
            )
          : ConstrainedBox(
              constraints: const BoxConstraints(maxHeight: 220),
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: forests
                      .map(
                        (f) => CheckboxListTile(
                          dense: true,
                          contentPadding: EdgeInsets.zero,
                          title: Text(f.name),
                          value: selectedForestIds.contains(f.id),
                          onChanged: (checked) =>
                              onChanged(f.id, checked ?? false),
                        ),
                      )
                      .toList(),
                ),
              ),
            ),
    );
  }
}

// Agent : sélection d'une seule forêt (dropdown simple).
class _ForestSingleSelector extends ConsumerWidget {
  final int? selectedForestId;
  final ValueChanged<int?> onChanged;

  const _ForestSingleSelector({
    required this.selectedForestId,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final forestsAsync = ref.watch(forestsProvider);

    return forestsAsync.when(
      loading: () => const LinearProgressIndicator(),
      error: (e, _) => Text(
        '${l.errorPrefix} $e',
        style: const TextStyle(color: AppColors.danger),
      ),
      data: (forests) {
        if (forests.isEmpty) {
          return Text(
            l.noForestsRegistered,
            style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 13),
          );
        }

        // Si la forêt actuellement assignée n'existe plus dans la liste
        // chargée (ex: supprimée ou recréée avec un nouvel id côté
        // backend), on l'ajoute quand même comme item "orphelin" pour que
        // le DropdownButtonFormField trouve toujours exactement une
        // correspondance pour sa valeur initiale (sinon Flutter plante :
        // "There should be exactly one item with [DropdownButton]'s
        // value").
        final hasSelected =
            selectedForestId == null ||
            forests.any((f) => f.id == selectedForestId);

        return DropdownButtonFormField<int?>(
          initialValue: selectedForestId,
          decoration: InputDecoration(
            labelText: l.chooseForest,
            prefixIcon: const Icon(Icons.forest_outlined),
          ),
          items: [
            DropdownMenuItem<int?>(value: null, child: Text(l.noNoneF)),
            if (!hasSelected)
              DropdownMenuItem<int?>(
                value: selectedForestId,
                child: Text(
                  '${l.forests} #$selectedForestId (introuvable)',
                  style: const TextStyle(
                    fontStyle: FontStyle.italic,
                    color: AppColors.danger,
                  ),
                ),
              ),
            ...forests.map(
              (f) =>
                  DropdownMenuItem<int?>(value: f.id, child: Text(f.name)),
            ),
          ],
          onChanged: onChanged,
        );
      },
    );
  }
}

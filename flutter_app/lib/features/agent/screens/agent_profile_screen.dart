import 'package:flutter/material.dart';
import 'package:flutter_app/core/extensions/context_ext.dart';
import 'package:flutter_app/core/theme/app_colors.dart';
import 'package:flutter_app/core/widgets/async_value_widget.dart';
import 'package:flutter_app/features/admin/providers/forest_provider.dart';
import 'package:flutter_app/features/auth/providers/auth_provider.dart';
import 'package:flutter_app/features/incidents/providers/incident_provider.dart';
import 'package:flutter_app/features/shared/providers/profile_provider.dart';
import 'package:flutter_app/features/shared/widgets/profile_header.dart';
import 'package:flutter_app/features/shared/widgets/profile_info_tile.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

class AgentProfileScreen extends ConsumerWidget {
  const AgentProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final profileAsync = ref.watch(myProfileProvider);

    return Scaffold(
      backgroundColor: const Color(0xFFF7F8F7),
      appBar: AppBar(
        title: Text(l.myProfile),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_outlined),
            onPressed: () => ref.invalidate(myProfileProvider),
          ),
        ],
      ),
      body: AsyncValueWidget(
        value: profileAsync,
        builder: (user) => RefreshIndicator(
          onRefresh: () async => ref.invalidate(myProfileProvider),
          child: ListView(
            padding: const EdgeInsets.only(top: 8, bottom: 32),
            children: [
              // ── Header (bannière forêt + avatar + nom + badges) ────────
              ProfileHeader(
                user: user,
                onEditName: () =>
                    _showEditNameDialog(context, ref, user.fullName),
              ),
              const SizedBox(height: 20),

              // ── Account info ─────────────────────────────────────────
              _SectionCard(
                icon: Icons.person_outline,
                title: l.accountInfo,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    IntrinsicHeight(
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Expanded(
                            child: ProfileInfoTile(
                              icon: Icons.badge_outlined,
                              label: l.identifier,
                              value: '#${user.id}',
                            ),
                          ),
                          VerticalDivider(
                            color: Colors.black.withValues(alpha: 0.08),
                            width: 24,
                            thickness: 1,
                          ),
                          Expanded(
                            child: ProfileInfoTile(
                              icon: Icons.email_outlined,
                              label: l.emailAddress,
                              value: user.email,
                            ),
                          ),
                          VerticalDivider(
                            color: Colors.black.withValues(alpha: 0.08),
                            width: 24,
                            thickness: 1,
                          ),
                          Expanded(
                            child: ProfileInfoTile(
                              icon: Icons.verified_outlined,
                              label: l.status,
                              value: user.isActive ? l.active : l.inactive,
                              iconColor: user.isActive
                                  ? AppColors.success
                                  : AppColors.danger,
                              valueColor: user.isActive
                                  ? AppColors.success
                                  : AppColors.danger,
                            ),
                          ),
                          VerticalDivider(
                            color: Colors.black.withValues(alpha: 0.08),
                            width: 24,
                            thickness: 1,
                          ),
                          Expanded(
                            child: ProfileInfoTile(
                              icon: Icons.calendar_month_outlined,
                              label: l.memberSince,
                              value: DateFormat(
                                'dd MMMM yyyy',
                                l.localeName,
                              ).format(user.createdAt),
                            ),
                          ),
                        ],
                      ),
                    ),
                    if (user.cin != null || user.phoneNumber != null) ...[
                      const SizedBox(height: 16),
                      IntrinsicHeight(
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            if (user.cin != null)
                              Expanded(
                                child: ProfileInfoTile(
                                  icon: Icons.credit_card_outlined,
                                  label: l.cin,
                                  value: user.cin!,
                                ),
                              ),
                            if (user.cin != null && user.phoneNumber != null)
                              VerticalDivider(
                                color: Colors.black.withValues(alpha: 0.08),
                                width: 24,
                                thickness: 1,
                              ),
                            if (user.phoneNumber != null)
                              Expanded(
                                child: ProfileInfoTile(
                                  icon: Icons.phone_outlined,
                                  label: l.phone,
                                  value: user.phoneNumber!,
                                  trailing: IconButton(
                                    icon: const Icon(
                                      Icons.edit_outlined,
                                      size: 16,
                                    ),
                                    tooltip: l.editPhone,
                                    onPressed: () => _showEditPhoneDialog(
                                      context,
                                      ref,
                                      user.phoneNumber!,
                                    ),
                                  ),
                                ),
                              ),
                          ],
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              const SizedBox(height: 12),

              // ── Incident stats ───────────────────────────────────────
              const _AgentIncidentStats(),
              const SizedBox(height: 12),

              // ── Forest assignment ─────────────────────────────────────
              _SectionCard(
                icon: Icons.forest_outlined,
                title: l.assignedForest,
                child: user.forestId != null
                    ? _ForestAssignmentTile(forestId: user.forestId!)
                    : _EmptyForestTile(subtitle: l.contactSupervisor),
              ),
              const SizedBox(height: 12),

              // ── Logout ───────────────────────────────────────────────
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.danger,
                      side: const BorderSide(color: AppColors.danger),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    icon: const Icon(Icons.logout_outlined),
                    label: Text(l.disconnect),
                    onPressed: () => ref.read(authProvider.notifier).logout(),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _showEditNameDialog(
    BuildContext context,
    WidgetRef ref,
    String currentName,
  ) {
    final ctrl = TextEditingController(text: currentName);
    showDialog(
      context: context,
      builder: (_) => _EditNameDialog(
        controller: ctrl,
        onSave: (name) =>
            ref.read(profileUpdateProvider.notifier).updateName(name),
      ),
    );
  }
}

void _showEditPhoneDialog(
  BuildContext context,
  WidgetRef ref,
  String currentPhone,
) {
  final l = context.l10n;
  final ctrl = TextEditingController(text: currentPhone);
  showDialog(
    context: context,
    builder: (dialogContext) => AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      title: Text(l.editPhone),
      content: TextField(
        controller: ctrl,
        keyboardType: TextInputType.phone,
        decoration: InputDecoration(
          labelText: l.phoneOptional,
          prefixIcon: const Icon(Icons.phone_outlined),
        ),
        autofocus: true,
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(dialogContext),
          child: Text(l.cancel),
        ),
        FilledButton(
          onPressed: () async {
            final phone = ctrl.text.trim();
            if (phone.isNotEmpty) {
              await ref.read(profileUpdateProvider.notifier).updatePhone(phone);
            }
            if (context.mounted) Navigator.pop(dialogContext);
          },
          child: Text(l.save),
        ),
      ],
    ),
  );
}

// ── Section card wrapper (icône + titre + séparateur + contenu) ───────────

class _SectionCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final Widget child;

  const _SectionCard({
    required this.icon,
    required this.title,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Card(
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: BorderSide(color: Colors.black.withValues(alpha: 0.05)),
        ),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  CircleAvatar(
                    radius: 15,
                    backgroundColor:
                        AppColors.primaryGreen.withValues(alpha: 0.12),
                    child: Icon(icon, size: 16, color: AppColors.primaryGreen),
                  ),
                  const SizedBox(width: 10),
                  Text(
                    title,
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                  ),
                ],
              ),
              const Divider(height: 24),
              child,
            ],
          ),
        ),
      ),
    );
  }
}

// ── Agent incident stats ───────────────────────────────────────────────────

class _AgentIncidentStats extends ConsumerWidget {
  const _AgentIncidentStats();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final incidentsAsync = ref.watch(myIncidentsProvider);

    return _SectionCard(
      icon: Icons.flag_outlined,
      title: l.myReports,
      child: incidentsAsync.when(
        loading: () => const Padding(
          padding: EdgeInsets.symmetric(vertical: 12),
          child: Center(child: CircularProgressIndicator()),
        ),
        error: (e, _) => Text(
          '${l.errorPrefix} $e',
          style: const TextStyle(fontSize: 12),
        ),
        data: (incidents) {
          final total = incidents.length;
          final inProgress =
              incidents.where((i) => i.status == 'in_progress').length;
          final resolved =
              incidents.where((i) => i.status == 'resolved').length;
          final rejected =
              incidents.where((i) => i.status == 'rejected').length;

          return Row(
            children: [
              _StatChip(
                value: total,
                label: l.total,
                color: AppColors.primaryGreen,
                icon: Icons.notifications_none_rounded,
              ),
              const SizedBox(width: 8),
              _StatChip(
                value: inProgress,
                label: l.inProgress,
                color: AppColors.warning,
                icon: Icons.hourglass_bottom_rounded,
              ),
              const SizedBox(width: 8),
              _StatChip(
                value: resolved,
                label: l.resolved,
                color: AppColors.info,
                icon: Icons.check_circle_outline_rounded,
              ),
              const SizedBox(width: 8),
              _StatChip(
                value: rejected,
                label: l.rejected,
                color: AppColors.danger,
                icon: Icons.cancel_outlined,
              ),
            ],
          );
        },
      ),
    );
  }
}

class _StatChip extends StatelessWidget {
  final int value;
  final String label;
  final Color color;
  final IconData icon;

  const _StatChip({
    required this.value,
    required this.label,
    required this.color,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 10),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '$value',
                  style: TextStyle(
                    fontWeight: FontWeight.w800,
                    fontSize: 22,
                    color: color,
                  ),
                ),
                CircleAvatar(
                  radius: 12,
                  backgroundColor: color.withValues(alpha: 0.18),
                  child: Icon(icon, size: 13, color: color),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: const TextStyle(fontSize: 11, color: Colors.black54),
            ),
          ],
        ),
      ),
    );
  }
}

// ── Forest assignment ─────────────────────────────────────────────────────

class _ForestAssignmentTile extends ConsumerWidget {
  final int forestId;

  const _ForestAssignmentTile({required this.forestId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final forestAsync = ref.watch(forestProvider(forestId));

    return forestAsync.when(
      loading: () => const LinearProgressIndicator(),
      error: (_, __) => Text('${l.forests} #$forestId'),
      data: (forest) => Row(
        children: [
          Expanded(
            child: Text(
              forest.name,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
            ),
          ),
          const Icon(Icons.chevron_right, color: Colors.black38),
        ],
      ),
    );
  }
}

class _EmptyForestTile extends StatelessWidget {
  final String subtitle;
  const _EmptyForestTile({required this.subtitle});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        const Icon(Icons.info_outline, color: Colors.grey, size: 18),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            subtitle,
            style: const TextStyle(fontSize: 12, color: Colors.black54),
          ),
        ),
      ],
    );
  }
}

// ── Edit name dialog ─────────────────────────────────────────────────────

class _EditNameDialog extends StatelessWidget {
  final TextEditingController controller;
  final Future<void> Function(String) onSave;
  const _EditNameDialog({required this.controller, required this.onSave});

  @override
  Widget build(BuildContext context) {
    final l = context.l10n;
    return AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
      title: Text(l.editNameTitle),
      content: TextField(
        controller: controller,
        decoration: InputDecoration(
          labelText: l.fullNameRequired,
          prefixIcon: const Icon(Icons.person_outline),
        ),
        autofocus: true,
        textCapitalization: TextCapitalization.words,
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: Text(l.cancel),
        ),
        FilledButton(
          onPressed: () async {
            final name = controller.text.trim();
            if (name.isNotEmpty) await onSave(name);
            if (context.mounted) Navigator.pop(context);
          },
          child: Text(l.save),
        ),
      ],
    );
  }
}
import 'package:flutter/material.dart';
import 'package:flutter_app/core/extensions/context_ext.dart';
import 'package:flutter_app/core/theme/app_colors.dart';
import 'package:flutter_app/core/widgets/app_background.dart';
import 'package:flutter_app/features/auth/providers/auth_provider.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

class AdminShell extends ConsumerWidget {
  final Widget child;
  const AdminShell({super.key, required this.child});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final isWide = MediaQuery.of(context).size.width > 800;
    return isWide ? _WideLayout(child: child) : _NarrowLayout(child: child);
  }
}

class _NavItem {
  final String label;
  final IconData icon;
  final String route;
  const _NavItem(this.label, this.icon, this.route);
}

List<_NavItem> _buildNavItems(BuildContext context) {
  final l = context.l10n;
  return [
    _NavItem(l.dashboard, Icons.dashboard_outlined, '/admin/dashboard'),
    // analytics route removed — charts are now part of the dashboard
    _NavItem(l.forests, Icons.forest_outlined, '/admin/forests'),
    _NavItem(l.users, Icons.people_outline, '/admin/users'),
    _NavItem(l.roles, Icons.shield_outlined, '/admin/roles'),
  ];
}

class _WideLayout extends ConsumerWidget {
  final Widget child;
  const _WideLayout({required this.child});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final navItems = _buildNavItems(context);
    final location = GoRouterState.of(context).matchedLocation;
    final user = ref.watch(authProvider).user;
    final selectedIndex = navItems.indexWhere(
      (n) => location.startsWith(n.route),
    );

    return Scaffold(
      body: Row(
        children: [
          // ── Sidebar avec fond agent.jpg (même thème que SupervisorShell) ──
          SizedBox(
            width: 240,
            child: Stack(
              children: [
                // Fond photo
                Positioned.fill(
                  child: Opacity(
                    opacity: AppBackground.defaultOpacity,
                    child: Image.asset(
                      'assets/images/agent.jpg',
                      fit: BoxFit.cover,
                    ),
                  ),
                ),
                // Voile vert — même dégradé que SupervisorShell
                // (0D3B2C → 04291C), laisse transparaître le motif du fond
                Positioned.fill(
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topCenter,
                        end: Alignment.bottomCenter,
                        colors: [
                          const Color(0xFF0D3B2C).withValues(alpha: 0.85),
                          const Color(0xFF04291C).withValues(alpha: 0.92),
                        ],
                      ),
                    ),
                  ),
                ),
                // Contenu de la sidebar
                Material(
                  color: Colors.transparent,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Logo / brand area
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.fromLTRB(14, 15, 8, 15),
                        decoration: BoxDecoration(
                          color: AppColors.primaryGreen.withValues(alpha: 0.95),
                        ),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.center,
                          children: [
                            Image.asset(
                              'assets/images/logo-ghabetna.png',
                              height: 75,
                            ),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisAlignment: MainAxisAlignment.center,
                                children: [
                                  Text(
                                    l.appTitle,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: Theme.of(context)
                                        .textTheme
                                        .titleMedium
                                        ?.copyWith(
                                          color: Colors.white,
                                          fontWeight: FontWeight.w800,
                                        ),
                                  ),
                                  Text(
                                    l.administration,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: Theme.of(context)
                                        .textTheme
                                        .labelSmall
                                        ?.copyWith(color: Colors.white70),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                      // User info chip — carte arrondie semi-transparente
                      if (user != null)
                        Padding(
                          padding: const EdgeInsets.fromLTRB(12, 16, 12, 4),
                          child: Material(
                            color: Colors.black.withValues(alpha: 0.18),
                            borderRadius: BorderRadius.circular(10),
                            child: InkWell(
                              borderRadius: BorderRadius.circular(10),
                              onTap: () => context.go('/admin/profile'),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 12,
                                  vertical: 10,
                                ),
                                child: Row(
                                  children: [
                                    CircleAvatar(
                                      radius: 16,
                                      backgroundColor: AppColors.sidebarActive
                                          .withValues(alpha: 0.5),
                                      child: Text(
                                        user.fullName.isNotEmpty
                                            ? user.fullName[0].toUpperCase()
                                            : '?',
                                        style: const TextStyle(
                                          color: Colors.white,
                                          fontSize: 13,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ),
                                    const SizedBox(width: 10),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            user.fullName,
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: Theme.of(context)
                                                .textTheme
                                                .bodySmall
                                                ?.copyWith(
                                                  color: Colors.white,
                                                  fontWeight: FontWeight.w600,
                                                ),
                                          ),
                                          Text(
                                            l.administration,
                                            style: Theme.of(context)
                                                .textTheme
                                                .labelSmall
                                                ?.copyWith(
                                                  color: Colors.white70,
                                                ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ),
                      Divider(
                        color: Colors.white.withValues(alpha: 0.15),
                        height: 1,
                        indent: 16,
                        endIndent: 16,
                      ),
                      const SizedBox(height: 8),
                      // Nav items
                      Expanded(
                        child: ListView.builder(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 4,
                          ),
                          itemCount: navItems.length,
                          itemBuilder: (_, i) {
                            final item = navItems[i];
                            final isActive = i == selectedIndex;
                            return Container(
                              margin: const EdgeInsets.only(bottom: 4),
                              clipBehavior: Clip.antiAlias,
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Material(
                                color: isActive
                                    ? AppColors.sidebarActive
                                    : Colors.transparent,
                                borderRadius: BorderRadius.circular(8),
                                child: ListTile(
                                  dense: true,
                                  leading: Icon(
                                    item.icon,
                                    color: isActive
                                        ? Colors.white
                                        : Colors.white.withValues(alpha: 0.8),
                                    size: 20,
                                  ),
                                  title: Text(
                                    item.label,
                                    style: Theme.of(context)
                                        .textTheme
                                        .bodyMedium
                                        ?.copyWith(
                                          color: Colors.white,
                                          fontWeight: isActive
                                              ? FontWeight.w600
                                              : FontWeight.w400,
                                        ),
                                  ),
                                  onTap: () => context.go(item.route),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                      // Divider + Logout
                      Divider(
                        color: Colors.white.withValues(alpha: 0.15),
                        height: 1,
                      ),
                      ListTile(
                        contentPadding:
                            const EdgeInsets.fromLTRB(20, 8, 20, 20),
                        leading: Icon(
                          Icons.logout,
                          color: Colors.white.withValues(alpha: 0.85),
                          size: 20,
                        ),
                        title: Text(
                          l.disconnect,
                          style: Theme.of(context).textTheme.bodyMedium
                              ?.copyWith(
                                color: Colors.white.withValues(alpha: 0.9),
                              ),
                        ),
                        onTap: () => ref.read(authProvider.notifier).logout(),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          // ── Content area ──
          Expanded(child: child),
        ],
      ),
    );
  }
}

class _NarrowLayout extends ConsumerWidget {
  final Widget child;
  const _NarrowLayout({required this.child});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = context.l10n;
    final navItems = _buildNavItems(context);

    return Scaffold(
      appBar: AppBar(
        title: Text(l.appTitle, style: const TextStyle(color: Colors.white)),
        iconTheme: const IconThemeData(color: Colors.white),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout_outlined, color: Colors.white),
            tooltip: l.disconnect,
            onPressed: () => ref.read(authProvider.notifier).logout(),
          ),
        ],
        flexibleSpace: Stack(
          fit: StackFit.expand,
          children: [
            Opacity(
              opacity: AppBackground.defaultOpacity,
              child: Image.asset('assets/images/agent.jpg', fit: BoxFit.cover),
            ),
            DecoratedBox(
              decoration: BoxDecoration(
                color: const Color(0xFF0D3B2C).withValues(alpha: 0.85),
              ),
            ),
          ],
        ),
      ),
      body: child,
      bottomNavigationBar: Stack(
        fit: StackFit.passthrough,
        children: [
          Positioned.fill(
            child: Opacity(
              opacity: AppBackground.defaultOpacity,
              child: Image.asset('assets/images/agent.jpg', fit: BoxFit.cover),
            ),
          ),
          Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: const Color(0xFF04291C).withValues(alpha: 0.9),
              ),
            ),
          ),
          NavigationBar(
            backgroundColor: Colors.transparent,
            indicatorColor: AppColors.sidebarActive,
            destinations: navItems
                .map(
                  (n) => NavigationDestination(
                    icon: Icon(
                      n.icon,
                      color: Colors.white.withValues(alpha: 0.7),
                    ),
                    selectedIcon: Icon(n.icon, color: Colors.white),
                    label: n.label,
                  ),
                )
                .toList(),
            onDestinationSelected: (i) => context.go(navItems[i].route),
          ),
        ],
      ),
    );
  }
}
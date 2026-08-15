import 'package:flutter/material.dart';

/// Fond d'écran forestier partagé par toutes les pages de l'application.
///
/// Avant, chaque écran dupliquait son propre `Stack` avec
/// `Image.asset('assets/images/agent.jpg')`, parfois avec une opacité
/// différente (0.18, un voile blanc à 0.72, ou même aucune atténuation du
/// tout). Ce widget centralise l'image et son atténuation ("graduation")
/// pour que toutes les pages aient exactement le même rendu, et pour
/// n'avoir qu'un seul endroit à modifier si l'image ou l'opacité change.
class AppBackground extends StatelessWidget {
  static const String _asset = 'assets/images/agent.jpg';

  /// Opacité par défaut utilisée sur toutes les pages, pour garder une
  /// atténuation identique partout. Modifie cette valeur pour changer la
  /// "graduation" de fond sur TOUTE l'application en un seul endroit.
  ///
  /// 0.28 est un compromis volontaire : assez visible pour que
  /// l'illustration reste reconnaissable (contrairement à 0.18, jugé trop
  /// effacé), mais assez discret pour ne pas nuire à la lisibilité du texte
  /// affiché par-dessus, y compris sur les écrans où le texte n'est pas
  /// dans une carte blanche (ex: AgentHomeScreen).
  static const double defaultOpacity = 0.28;

  /// Contenu affiché par-dessus le fond (ex: le corps du Scaffold).
  final Widget child;

  /// Opacité de l'image de fond. [defaultOpacity] par défaut.
  final double opacity;

  const AppBackground({
    super.key,
    required this.child,
    this.opacity = defaultOpacity,
  });

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        Opacity(
          opacity: opacity,
          child: Image.asset(_asset, fit: BoxFit.cover),
        ),
        child,
      ],
    );
  }
}

/// Illustration décorative ancrée en bas de page, utilisée sur les écrans
/// de liste (admin/superviseur). Utilise la même atténuation
/// ([AppBackground.defaultOpacity]) que [AppBackground] pour que la
/// "graduation" du fond soit identique sur TOUTES les interfaces, qu'elles
/// affichent le fond en plein écran ou en illustration ancrée en bas.
class AppBackgroundIllustration extends StatelessWidget {
  final double opacity;

  const AppBackgroundIllustration({
    super.key,
    this.opacity = AppBackground.defaultOpacity,
  });

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.bottomCenter,
      child: Opacity(
        opacity: opacity,
        child: Image.asset(
          AppBackground._asset,
          width: double.infinity,
          fit: BoxFit.fitWidth,
        ),
      ),
    );
  }
}

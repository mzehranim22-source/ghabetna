import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

/// L'application ne propose que le français. Ce provider est conservé
/// (au lieu d'un Locale('fr') codé en dur partout) pour que le thème et
/// MaterialApp.router continuent de lire la langue depuis un seul endroit.
final localeProvider = Provider<Locale>((ref) => const Locale('fr'));

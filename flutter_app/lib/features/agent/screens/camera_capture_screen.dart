import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:flutter_app/core/extensions/context_ext.dart';

/// Écran de capture photo pour le WEB et les ORDINATEURS (Windows…).
///
/// `image_picker` ne sait pas ouvrir la webcam sur ces plateformes
/// (`ImageSource.camera` ouvre un sélecteur de fichiers, ou ne fait rien),
/// donc on utilise le plugin `camera` (getUserMedia sur le web, API native sur
/// Windows). Sur Android / iOS on continue d'utiliser l'appareil photo du
/// système via `image_picker`.
///
/// Retourne le [XFile] de la photo prise via `Navigator.pop`, ou `null` si
/// l'utilisateur ferme l'écran.
class CameraCaptureScreen extends StatefulWidget {
  final List<CameraDescription> cameras;
  const CameraCaptureScreen({super.key, required this.cameras});

  @override
  State<CameraCaptureScreen> createState() => _CameraCaptureScreenState();
}

class _CameraCaptureScreenState extends State<CameraCaptureScreen> {
  CameraController? _controller;
  int _cameraIndex = 0;
  bool _initializing = true;
  bool _capturing = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    // Préfère la caméra arrière si elle existe (téléphone ouvert dans un
    // navigateur), sinon la première caméra (webcam d'ordinateur).
    final back = widget.cameras.indexWhere(
      (c) => c.lensDirection == CameraLensDirection.back,
    );
    _cameraIndex = back >= 0 ? back : 0;
    _startCamera();
  }

  Future<void> _startCamera() async {
    setState(() {
      _initializing = true;
      _failed = false;
    });
    final old = _controller;
    _controller = null;
    await old?.dispose();

    final controller = CameraController(
      widget.cameras[_cameraIndex],
      ResolutionPreset.high,
      enableAudio: false, // pas besoin du micro → pas de permission en plus
    );
    try {
      await controller.initialize();
      if (!mounted) {
        await controller.dispose();
        return;
      }
      setState(() {
        _controller = controller;
        _initializing = false;
      });
    } catch (e) {
      debugPrint('Camera init error: $e');
      await controller.dispose();
      if (mounted) {
        setState(() {
          _failed = true;
          _initializing = false;
        });
      }
    }
  }

  Future<void> _switchCamera() async {
    if (widget.cameras.length < 2) return;
    _cameraIndex = (_cameraIndex + 1) % widget.cameras.length;
    await _startCamera();
  }

  Future<void> _capture() async {
    final controller = _controller;
    if (controller == null || !controller.value.isInitialized || _capturing) {
      return;
    }
    setState(() => _capturing = true);
    try {
      final shot = await controller.takePicture();
      if (mounted) Navigator.of(context).pop(shot);
    } catch (e) {
      debugPrint('Camera capture error: $e');
      if (mounted) {
        setState(() => _capturing = false);
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(context.l10n.cameraOpenError)));
      }
    }
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l = context.l10n;
    final controller = _controller;

    Widget body;
    if (_initializing) {
      body = const Center(child: CircularProgressIndicator());
    } else if (_failed || controller == null) {
      body = Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.videocam_off, size: 48, color: Colors.white70),
              const SizedBox(height: 12),
              Text(
                l.cameraOpenError,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white),
              ),
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: _startCamera,
                child: Text(l.retry),
              ),
            ],
          ),
        ),
      );
    } else {
      body = Center(child: CameraPreview(controller));
    }

    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text(l.camera),
        actions: [
          if (widget.cameras.length > 1)
            IconButton(
              icon: const Icon(Icons.cameraswitch),
              onPressed: _initializing ? null : _switchCamera,
            ),
        ],
      ),
      body: SafeArea(child: body),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerFloat,
      floatingActionButton: (_failed || _initializing || controller == null)
          ? null
          : FloatingActionButton.extended(
              onPressed: _capturing ? null : _capture,
              icon: _capturing
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.camera_alt),
              label: Text(l.takePhoto),
            ),
    );
  }
}

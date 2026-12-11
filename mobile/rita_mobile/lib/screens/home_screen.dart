import 'dart:typed_data';
import 'package:flutter/foundation.dart';
import 'package:universal_io/io.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../api/rita_client.dart';
import 'result_screen.dart';

/// Écran principal de l'application
/// Permet de sélectionner une image et de lancer l'analyse
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  XFile? _image;
  bool _isLoading = false;
  String? _errorMessage;
  
  // Configuration du client API (à extraire dans un provider plus tard)
  // ⚠️ IMPORTANT: Adaptez cette URL selon votre environnement:
  // - Chrome/Web: http://localhost:8000 ou http://127.0.0.1:8000
  // - Émulateur Android: http://10.0.2.2:8000 (spécial - pointe vers l'hôte)
  // - iOS Simulator: http://localhost:8000
  // - Téléphones physiques: http://<IP_LOCALE_DE_VOTRE_PC>:8000 (ex: http://192.168.1.68:8000)
  // 
  // 📝 Pour trouver votre IP locale: ipconfig (Windows) ou ifconfig (Mac/Linux)
  // ⚠️  Vérifiez aussi que:
  //   1. Le serveur est démarré avec: python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
  //   2. Le firewall autorise le port 8000 (Windows: autorisez le port 8000 TCP)
  //   3. Pour Chrome: utilisez localhost ou 127.0.0.1
  final RitaClient _client = RitaClient(
    baseUrl: kIsWeb ? 'http://localhost:8000' : 'http://10.0.2.2:8000',
    apiKey: '', // Auth désactivée dans .env.local (RITA_API_AUTH_ENABLED=0)
  );

  @override
  void initState() {
    super.initState();
    _checkApiHealth();
  }

  /// Vérifie que l'API est accessible au démarrage
  Future<void> _checkApiHealth() async {
    try {
      // Ne pas bloquer l'UI, juste vérifier en arrière-plan
      await _client.checkHealth();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('API RITA connectée ✅'),
            backgroundColor: Colors.green,
            duration: Duration(seconds: 2),
          ),
        );
      }
    } catch (e) {
      // Ne pas afficher d'erreur au démarrage, l'utilisateur verra au moment de l'analyse
      debugPrint('Health check échoué: $e');
    }
  }

  /// Sélectionne une image depuis la galerie ou la caméra
  Future<void> _pickImage(ImageSource source) async {
    try {
      final picker = ImagePicker();
      final pickedFile = await picker.pickImage(
        source: source,
        maxWidth: 1920,  // Réduire la taille pour éviter les timeouts
        maxHeight: 1080,
        imageQuality: 85,
      );

      if (pickedFile != null) {
        setState(() {
          _image = pickedFile;
          _errorMessage = null;
        });
      }
    } catch (e) {
      setState(() {
        _errorMessage = 'Erreur lors de la sélection: $e';
      });
    }
  }

  /// Lance l'analyse de l'image sélectionnée
  Future<void> _analyzeImage() async {
    if (_image == null) {
      setState(() {
        _errorMessage = 'Veuillez sélectionner une image d\'abord';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      // TODO: Récupérer la clé API depuis les paramètres utilisateur
      // Pour l'instant, on utilise une clé vide (à configurer dans l'API si nécessaire)
      final result = await _client.analyzeImage(_image!);

      // Naviguer vers l'écran de résultats
      if (mounted) {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => ResultScreen(analysisResult: result),
          ),
        );
      }
    } on RitaApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(e.userMessage),
            backgroundColor: Colors.red,
            duration: const Duration(seconds: 4),
          ),
        );
      }
      setState(() {
        _errorMessage = e.userMessage;
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Une erreur inattendue est survenue'),
            backgroundColor: Colors.red,
          ),
        );
      }
      setState(() {
        _errorMessage = 'Erreur: $e';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  /// Affiche un dialogue pour choisir entre galerie et caméra
  void _showImageSourceDialog() {
    showModalBottomSheet(
      context: context,
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                leading: const Icon(Icons.photo_library),
                title: const Text('Galerie'),
                subtitle: const Text('Sélectionner depuis vos photos'),
                onTap: () {
                  Navigator.pop(context);
                  _pickImage(ImageSource.gallery);
                },
              ),
              ListTile(
                leading: const Icon(Icons.camera_alt),
                title: const Text('Caméra'),
                subtitle: const Text('Prendre une nouvelle photo'),
                onTap: () {
                  Navigator.pop(context);
                  _pickImage(ImageSource.camera);
                },
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('RITA Vision Mobile'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings),
            onPressed: () {
              // TODO: Naviguer vers les paramètres
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Paramètres - À implémenter')),
              );
            },
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Logo/En-tête
            const SizedBox(height: 40),
            const Icon(
              Icons.remove_red_eye,
              size: 80,
              color: Color(0xFF1E88E5),
            ),
            const SizedBox(height: 16),
            const Text(
              'Analyse d\'images RITA',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1E88E5),
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            const Text(
              'Prenez ou sélectionnez une photo pour analyser',
              style: TextStyle(fontSize: 16, color: Colors.grey),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 40),

            // Aperçu de l'image
            if (_image != null) ...[
              Container(
                decoration: BoxDecoration(
                  border: Border.all(color: Colors.grey),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: FutureBuilder<Uint8List>(
                    future: _image!.readAsBytes(),
                    builder: (context, snapshot) {
                      if (snapshot.connectionState == ConnectionState.done && snapshot.hasData) {
                        return Image.memory(
                          snapshot.data!,
                          height: 300,
                          fit: BoxFit.cover,
                        );
                      }
                      return const Center(
                        child: CircularProgressIndicator(),
                      );
                    },
                  ),
                ),
              ),
              const SizedBox(height: 20),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  IconButton(
                    icon: const Icon(Icons.delete, color: Colors.red),
                    onPressed: () => setState(() => _image = null),
                  ),
                  const SizedBox(width: 8),
                  const Text('Supprimer'),
                ],
              ),
              const SizedBox(height: 20),
            ],

            // Bouton de sélection
            ElevatedButton.icon(
              onPressed: _showImageSourceDialog,
              icon: const Icon(Icons.add_a_photo),
              label: const Text('Sélectionner une image'),
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
              ),
            ),
            const SizedBox(height: 16),

            // Bouton d'analyse (désactivé si pas d'image ou en chargement)
            ElevatedButton.icon(
              onPressed: _image != null && !_isLoading ? _analyzeImage : null,
              icon: _isLoading
                  ? const SizedBox(
                      width: 24,
                      height: 24,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Icon(Icons.search),
              label: _isLoading
                  ? const Text('Analyse en cours...')
                  : const Text('Analyser l\'image'),
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                backgroundColor: Colors.green,
              ),
            ),

            // Message d'erreur
            if (_errorMessage != null) ...[
              const SizedBox(height: 20),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red.shade50,
                  border: Border.all(color: Colors.red.shade200),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  _errorMessage!,
                  style: const TextStyle(color: Colors.red),
                  textAlign: TextAlign.center,
                ),
              ),
            ],

            // Instructions
            const SizedBox(height: 40),
            const Divider(),
            const SizedBox(height: 16),
            const Text(
              '💡 Conseils:',
              style: TextStyle(fontWeight: FontWeight.bold),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            const Text(
              '• Utilisez des photos claires et bien éclairées\n'
              '• Évitez les images floues ou trop sombres\n'
              '• Le moteur détectera automatiquement les fallbacks si Mistral API est indisponible',
              style: TextStyle(fontSize: 14, color: Colors.grey),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}

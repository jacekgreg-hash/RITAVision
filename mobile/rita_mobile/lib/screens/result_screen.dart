import 'package:flutter/material.dart';

/// Écran d'affichage des résultats d'analyse
/// Reçoit les données brutes de l'API et les formate
class ResultScreen extends StatelessWidget {
  final Map<String, dynamic> analysisResult;

  const ResultScreen({super.key, required this.analysisResult});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Résultats de l\'analyse'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // En-tête avec métadonnées du moteur
            _buildEngineInfoCard(),
            const SizedBox(height: 20),

            // Légende Vision
            _buildSectionCard(
              title: '👁️ Légende Vision',
              content: _getVisionDescription(),
            ),
            const SizedBox(height: 16),

            // Résultats OCR
            _buildSectionCard(
              title: '📄 Texte OCR',
              content: _getOcrText(),
            ),
            const SizedBox(height: 16),

            // Candidats
            _buildSectionCard(
              title: '🎯 Candidats',
              content: _getCandidatesWidget(),
            ),
            const SizedBox(height: 16),

            // Décision finale
            _buildSectionCard(
              title: '✅ Décision finale',
              content: _getDecisionWidget(),
              isHighlighted: true,
            ),
            const SizedBox(height: 16),

            // Métadonnées complètes
            _buildSectionCard(
              title: 'ℹ️ Détails techniques',
              content: _getMetaDetails(),
            ),

            // Bouton pour retourner
            const SizedBox(height: 20),
            Center(
              child: ElevatedButton.icon(
                onPressed: () => Navigator.pop(context),
                icon: const Icon(Icons.arrow_back),
                label: const Text('Retour à l\'accueil'),
              ),
            ),
            const SizedBox(height: 20),
          ],
        ),
      ),
    );
  }

  /// Construit une carte pour une section de résultats
  Widget _buildSectionCard({
    required String title,
    required Widget content,
    bool isHighlighted = false,
  }) {
    return Card(
      elevation: 2,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: isHighlighted ? Colors.green : Colors.grey.shade300,
          width: isHighlighted ? 2 : 1,
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: isHighlighted ? Colors.green.shade800 : Colors.black87,
              ),
            ),
            const SizedBox(height: 12),
            content,
          ],
        ),
      ),
    );
  }

  /// Construit la carte d'information sur le moteur utilisé
  Widget _buildEngineInfoCard() {
    final meta = analysisResult['meta'] as Map<String, dynamic>? ?? {};
    final visionEngine = meta['vision_engine_used'] as String? ?? 'Inconnu';
    final ocrEngine = meta['ocr_engine_used'] as String? ?? 'Inconnu';
    final visionFallback = meta['vision_fallback_warning'] as String?;
    final ocrFallback = meta['ocr_fallback_warning'] as String?;

    final hasFallback = visionFallback != null || ocrFallback != null;

    return Card(
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: hasFallback ? Colors.amber : Colors.blue,
          width: 2,
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  hasFallback ? Icons.warning_amber : Icons.check_circle,
                  color: hasFallback ? Colors.amber : Colors.blue,
                  size: 24,
                ),
                const SizedBox(width: 8),
                Text(
                  'Moteurs utilisés',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: hasFallback ? Colors.amber.shade800 : Colors.blue.shade800,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Vision: ', style: TextStyle(fontWeight: FontWeight.bold)),
                Expanded(
                  child: Text(
                    visionEngine,
                    style: TextStyle(
                      color: visionEngine.contains('fallback') ? Colors.orange : Colors.black,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('OCR: ', style: TextStyle(fontWeight: FontWeight.bold)),
                Expanded(
                  child: Text(
                    ocrEngine,
                    style: TextStyle(
                      color: ocrEngine.contains('fallback') ? Colors.orange : Colors.black,
                    ),
                  ),
                ),
              ],
            ),
            if (visionFallback != null) ...[
              const SizedBox(height: 8),
              const Divider(),
              const SizedBox(height: 8),
              Text(
                visionFallback,
                style: const TextStyle(
                  color: Colors.orange,
                  fontSize: 14,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ],
            if (ocrFallback != null) ...[
              const SizedBox(height: 4),
              Text(
                ocrFallback,
                style: const TextStyle(
                  color: Colors.orange,
                  fontSize: 14,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// Récupère la description de la vision
  Widget _getVisionDescription() {
    final description = analysisResult['vision'] as String? ?? 'Aucune légende générée';
    
    return Text(
      description,
      style: const TextStyle(fontSize: 16),
    );
  }

  /// Récupère le texte OCR
  Widget _getOcrText() {
    final ocrText = analysisResult['ocr'] as String? ?? 'Aucun texte détecté';
    
    if (ocrText.isEmpty) {
      return const Text('Aucun texte détecté', style: TextStyle(color: Colors.grey));
    }
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          ocrText,
          style: const TextStyle(
            fontSize: 15,
            fontFamily: 'monospace',
          ),
        ),
      ],
    );
  }

  /// Récupère la liste des candidats
  Widget _getCandidatesWidget() {
    final candidates = analysisResult['candidates'] as List<dynamic>?;
    
    if (candidates == null || candidates.isEmpty) {
      return const Text('Aucun candidat trouvé', style: TextStyle(color: Colors.grey));
    }
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: candidates.asMap().entries.map((entry) {
        final index = entry.key + 1;
        final candidate = entry.value as Map<String, dynamic>;
        final name = candidate['name'] as String? ?? 'Inconnu';
        final score = candidate['score'] as num? ?? 0;
        final confidence = candidate['confidence'] as num?;
        
        return Padding(
          padding: const EdgeInsets.only(bottom: 8.0),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '$index. ',
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      name,
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    if (confidence != null) ...[
                      Text(
                        'Confiance: ${(confidence * 100).toStringAsFixed(1)}%',
                        style: const TextStyle(fontSize: 14, color: Colors.grey),
                      ),
                    ],
                    if (score > 0) ...[
                      Text(
                        'Score: ${score.toStringAsFixed(2)}',
                        style: const TextStyle(fontSize: 14, color: Colors.grey),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }

  /// Récupère la décision finale
  Widget _getDecisionWidget() {
    final decision = analysisResult['decision'] as Map<String, dynamic>?;
    
    if (decision == null || decision.isEmpty) {
      return const Text('Aucune décision disponible', style: TextStyle(color: Colors.grey));
    }
    
    final category = decision['category'] as String? ?? 'Inconnu';
    final confidence = decision['confidence'] as num?;
    final explanation = decision['explanation'] as String?;
    final reference = decision['reference'] as String?;
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          category,
          style: const TextStyle(
            fontSize: 20,
            fontWeight: FontWeight.bold,
            color: Colors.green,
          ),
        ),
        if (confidence != null) ...[
          const SizedBox(height: 4),
          Text(
            'Confiance: ${(confidence * 100).toStringAsFixed(1)}%',
            style: const TextStyle(fontSize: 16),
          ),
        ],
        if (reference != null) ...[
          const SizedBox(height: 8),
          Text(
            'Référence: $reference',
            style: const TextStyle(fontSize: 14, color: Colors.grey),
          ),
        ],
        if (explanation != null) ...[
          const SizedBox(height: 8),
          const Divider(),
          const SizedBox(height: 8),
          Text(
            explanation,
            style: const TextStyle(fontSize: 15),
          ),
        ],
      ],
    );
  }

  /// Affiche les métadonnées complètes
  Widget _getMetaDetails() {
    final meta = analysisResult['meta'] as Map<String, dynamic>? ?? {};
    
    // Filtrer les clés techniques
    final filteredMeta = Map<String, dynamic>.from(meta);
    filteredMeta.remove('vision_engine_used');
    filteredMeta.remove('ocr_engine_used');
    filteredMeta.remove('vision_fallback_warning');
    filteredMeta.remove('ocr_fallback_warning');
    
    if (filteredMeta.isEmpty) {
      return const Text('Aucune métadonnée supplémentaire', style: TextStyle(color: Colors.grey));
    }
    
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: filteredMeta.entries.map<Widget>((entry) {
        return Padding(
          padding: const EdgeInsets.only(bottom: 4.0),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '${entry.key}: ',
                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
              ),
              Expanded(
                child: Text(
                  '${entry.value}',
                  style: const TextStyle(fontSize: 14),
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }
}

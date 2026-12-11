// ignore_for_file: invalid_annotation_target
// ignore_for_file: non_abstract_class_inherits_abstract_member

import 'package:freezed_annotation/freezed_annotation.dart';

part 'analysis_result.g.dart';
part 'analysis_result.freezed.dart';

/// Modèle de données pour les résultats d'analyse RITA
/// Ce fichier utilise freezed pour générer automatiquement:
/// - le constructeur
/// - toJson/fromJson
/// - copyWith
/// - == et hashCode
///
/// Pour générer le code, exécuter:
/// flutter pub run build_runner build

@freezed
class AnalysisResult with _$AnalysisResult {
  /// Crée un AnalysisResult à partir de données JSON
  const factory AnalysisResult({
    /// Légende générée par le moteur de vision
    String? vision,
    
    /// Texte extrait par l'OCR
    String? ocr,
    
    /// Liste des candidats identifiés
    @Default([]) List<Candidate> candidates,
    
    /// Décision finale de l'analyse
    Decision? decision,
    
    /// Métadonnées de l'analyse
    @Default(Meta()) Meta meta,
  }) = _AnalysisResult;

  /// Constructeur à partir de JSON
  factory AnalysisResult.fromJson(Map<String, dynamic> json) =>
      _$AnalysisResultFromJson(json);
}

/// Modèle pour un candidat identifié
@freezed
class Candidate with _$Candidate {
  const factory Candidate({
    /// Nom du candidat
    String? name,
    
    /// Catégorie
    String? category,
    
    /// Marque
    String? brand,
    
    /// Score de correspondance (0.0 - 1.0)
    double? score,
    
    /// Niveau de confiance (0.0 - 1.0)
    double? confidence,
    
    /// Caractéristiques
    @Default({}) Map<String, String> features,
    
    /// Référence catalogue
    String? reference,
  }) = _Candidate;

  factory Candidate.fromJson(Map<String, dynamic> json) =>
      _$CandidateFromJson(json);
}

/// Modèle pour la décision finale
@freezed
class Decision with _$Decision {
  const factory Decision({
    /// Catégorie finale
    String? category,
    
    /// Sous-catégorie
    String? subcategory,
    
    /// Confiance de la décision (0.0 - 1.0)
    double? confidence,
    
    /// Explication de la décision
    String? explanation,
    
    /// Référence tarifaire
    String? reference,
    
    /// Origine de la décision
    String? origin,
    
    /// Niveau de preuve (1, 2, 3)
    int? evidenceLevel,
  }) = _Decision;

  factory Decision.fromJson(Map<String, dynamic> json) =>
      _$DecisionFromJson(json);
}

/// Modèle pour les métadonnées
@freezed
class Meta with _$Meta {
  const factory Meta({
    /// Moteur de vision utilisé
    String? visionEngineUsed,
    
    /// Moteur OCR utilisé
    String? ocrEngineUsed,
    
    /// Avertissement de fallback pour la vision
    String? visionFallbackWarning,
    
    /// Avertissement de fallback pour l'OCR
    String? ocrFallbackWarning,
    
    /// Temps d'exécution (secondes)
    double? processingTime,
    
    /// Date de l'analyse
    String? timestamp,
    
    /// Nombre d'images analysées
    int? nbImagesAnalyzed,
    
    /// Nombre d'images non évaluées
    int? nbImagesNonEvaluees,
    
    /// Suivi des coûts
    CostTracking? suiviCouts,
  }) = _Meta;

  factory Meta.fromJson(Map<String, dynamic> json) =>
      _$MetaFromJson(json);
}

/// Modèle pour le suivi des coûts
@freezed
class CostTracking with _$CostTracking {
  const factory CostTracking({
    /// Nombre d'appels vision
    @Default(0) int visionCalls,
    
    /// Nombre d'appels OCR
    @Default(0) int ocrCalls,
    
    /// Nombre de requêtes web
    @Default(0) int webRequests,
    
    /// Nombre d'images web évaluées
    @Default(0) int webImagesEvaluated,
    
    /// Nombre d'appels LLM
    @Default(0) int llmCalls,
    
    /// Coût estimé
    double? coutEstime,
  }) = _CostTracking;

  factory CostTracking.fromJson(Map<String, dynamic> json) =>
      _$CostTrackingFromJson(json);
}

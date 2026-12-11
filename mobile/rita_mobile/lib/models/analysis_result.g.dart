// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'analysis_result.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_AnalysisResult _$AnalysisResultFromJson(Map<String, dynamic> json) =>
    _AnalysisResult(
      vision: json['vision'] as String?,
      ocr: json['ocr'] as String?,
      candidates:
          (json['candidates'] as List<dynamic>?)
              ?.map((e) => Candidate.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      decision: json['decision'] == null
          ? null
          : Decision.fromJson(json['decision'] as Map<String, dynamic>),
      meta: json['meta'] == null
          ? const Meta()
          : Meta.fromJson(json['meta'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$AnalysisResultToJson(_AnalysisResult instance) =>
    <String, dynamic>{
      'vision': instance.vision,
      'ocr': instance.ocr,
      'candidates': instance.candidates,
      'decision': instance.decision,
      'meta': instance.meta,
    };

_Candidate _$CandidateFromJson(Map<String, dynamic> json) => _Candidate(
  name: json['name'] as String?,
  category: json['category'] as String?,
  brand: json['brand'] as String?,
  score: (json['score'] as num?)?.toDouble(),
  confidence: (json['confidence'] as num?)?.toDouble(),
  features:
      (json['features'] as Map<String, dynamic>?)?.map(
        (k, e) => MapEntry(k, e as String),
      ) ??
      const {},
  reference: json['reference'] as String?,
);

Map<String, dynamic> _$CandidateToJson(_Candidate instance) =>
    <String, dynamic>{
      'name': instance.name,
      'category': instance.category,
      'brand': instance.brand,
      'score': instance.score,
      'confidence': instance.confidence,
      'features': instance.features,
      'reference': instance.reference,
    };

_Decision _$DecisionFromJson(Map<String, dynamic> json) => _Decision(
  category: json['category'] as String?,
  subcategory: json['subcategory'] as String?,
  confidence: (json['confidence'] as num?)?.toDouble(),
  explanation: json['explanation'] as String?,
  reference: json['reference'] as String?,
  origin: json['origin'] as String?,
  evidenceLevel: (json['evidenceLevel'] as num?)?.toInt(),
);

Map<String, dynamic> _$DecisionToJson(_Decision instance) => <String, dynamic>{
  'category': instance.category,
  'subcategory': instance.subcategory,
  'confidence': instance.confidence,
  'explanation': instance.explanation,
  'reference': instance.reference,
  'origin': instance.origin,
  'evidenceLevel': instance.evidenceLevel,
};

_Meta _$MetaFromJson(Map<String, dynamic> json) => _Meta(
  visionEngineUsed: json['visionEngineUsed'] as String?,
  ocrEngineUsed: json['ocrEngineUsed'] as String?,
  visionFallbackWarning: json['visionFallbackWarning'] as String?,
  ocrFallbackWarning: json['ocrFallbackWarning'] as String?,
  processingTime: (json['processingTime'] as num?)?.toDouble(),
  timestamp: json['timestamp'] as String?,
  nbImagesAnalyzed: (json['nbImagesAnalyzed'] as num?)?.toInt(),
  nbImagesNonEvaluees: (json['nbImagesNonEvaluees'] as num?)?.toInt(),
  suiviCouts: json['suiviCouts'] == null
      ? null
      : CostTracking.fromJson(json['suiviCouts'] as Map<String, dynamic>),
);

Map<String, dynamic> _$MetaToJson(_Meta instance) => <String, dynamic>{
  'visionEngineUsed': instance.visionEngineUsed,
  'ocrEngineUsed': instance.ocrEngineUsed,
  'visionFallbackWarning': instance.visionFallbackWarning,
  'ocrFallbackWarning': instance.ocrFallbackWarning,
  'processingTime': instance.processingTime,
  'timestamp': instance.timestamp,
  'nbImagesAnalyzed': instance.nbImagesAnalyzed,
  'nbImagesNonEvaluees': instance.nbImagesNonEvaluees,
  'suiviCouts': instance.suiviCouts,
};

_CostTracking _$CostTrackingFromJson(Map<String, dynamic> json) =>
    _CostTracking(
      visionCalls: (json['visionCalls'] as num?)?.toInt() ?? 0,
      ocrCalls: (json['ocrCalls'] as num?)?.toInt() ?? 0,
      webRequests: (json['webRequests'] as num?)?.toInt() ?? 0,
      webImagesEvaluated: (json['webImagesEvaluated'] as num?)?.toInt() ?? 0,
      llmCalls: (json['llmCalls'] as num?)?.toInt() ?? 0,
      coutEstime: (json['coutEstime'] as num?)?.toDouble(),
    );

Map<String, dynamic> _$CostTrackingToJson(_CostTracking instance) =>
    <String, dynamic>{
      'visionCalls': instance.visionCalls,
      'ocrCalls': instance.ocrCalls,
      'webRequests': instance.webRequests,
      'webImagesEvaluated': instance.webImagesEvaluated,
      'llmCalls': instance.llmCalls,
      'coutEstime': instance.coutEstime,
    };

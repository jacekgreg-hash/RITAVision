// GENERATED CODE - DO NOT MODIFY BY HAND
// coverage:ignore-file
// ignore_for_file: type=lint, type=warning, deprecated_member_use, deprecated_member_use_from_same_package
// ignore_for_file: unused_element, deprecated_member_use, deprecated_member_use_from_same_package, use_function_type_syntax_for_parameters, unnecessary_const, avoid_init_to_null, invalid_override_different_default_values_named, prefer_expression_function_bodies, annotate_overrides, invalid_annotation_target, unnecessary_question_mark

part of 'analysis_result.dart';

// **************************************************************************
// FreezedGenerator
// **************************************************************************

// GENERATED CODE - DO NOT MODIFY BY HAND
// dart format off
T _$identity<T>(T value) => value;

/// @nodoc
mixin _$AnalysisResult {

/// Légende générée par le moteur de vision
 String? get vision;/// Texte extrait par l'OCR
 String? get ocr;/// Liste des candidats identifiés
 List<Candidate> get candidates;/// Décision finale de l'analyse
 Decision? get decision;/// Métadonnées de l'analyse
 Meta get meta;
/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$AnalysisResultCopyWith<AnalysisResult> get copyWith => _$AnalysisResultCopyWithImpl<AnalysisResult>(this as AnalysisResult, _$identity);

  /// Serializes this AnalysisResult to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as AnalysisResult;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is AnalysisResult&&(identical(other.vision, _this.vision) || other.vision == _this.vision)&&(identical(other.ocr, _this.ocr) || other.ocr == _this.ocr)&&const DeepCollectionEquality().equals(other.candidates, _this.candidates)&&(identical(other.decision, _this.decision) || other.decision == _this.decision)&&(identical(other.meta, _this.meta) || other.meta == _this.meta));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as AnalysisResult;
  return Object.hash(runtimeType,_this.vision,_this.ocr,const DeepCollectionEquality().hash(_this.candidates),_this.decision,_this.meta);
}

@override
String toString() {
  final _this = this as AnalysisResult;
  return 'AnalysisResult(vision: ${_this.vision}, ocr: ${_this.ocr}, candidates: ${_this.candidates}, decision: ${_this.decision}, meta: ${_this.meta})';
}


}

/// @nodoc
abstract mixin class $AnalysisResultCopyWith<$Res>  {
  factory $AnalysisResultCopyWith(AnalysisResult value, $Res Function(AnalysisResult) _then) = _$AnalysisResultCopyWithImpl;
@useResult
$Res call({
 String? vision, String? ocr, List<Candidate> candidates, Decision? decision, Meta meta
});


$DecisionCopyWith<$Res>? get decision;$MetaCopyWith<$Res> get meta;

}
/// @nodoc
class _$AnalysisResultCopyWithImpl<$Res>
    implements $AnalysisResultCopyWith<$Res> {
  _$AnalysisResultCopyWithImpl(this._self, this._then);

  final AnalysisResult _self;
  final $Res Function(AnalysisResult) _then;

/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? vision = freezed,Object? ocr = freezed,Object? candidates = null,Object? decision = freezed,Object? meta = null,}) {
  return _then(AnalysisResult(
vision: freezed == vision ? _self.vision : vision // ignore: cast_nullable_to_non_nullable
as String?,ocr: freezed == ocr ? _self.ocr : ocr // ignore: cast_nullable_to_non_nullable
as String?,candidates: null == candidates ? _self.candidates : candidates // ignore: cast_nullable_to_non_nullable
as List<Candidate>,decision: freezed == decision ? _self.decision : decision // ignore: cast_nullable_to_non_nullable
as Decision?,meta: null == meta ? _self.meta : meta // ignore: cast_nullable_to_non_nullable
as Meta,
  ));
}
/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$DecisionCopyWith<$Res>? get decision {
    if (_self.decision == null) {
    return null;
  }

  return $DecisionCopyWith<$Res>(_self.decision!, (value) {
    return _then(_self.copyWith(decision: value));
  });
}/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$MetaCopyWith<$Res> get meta {
  
  return $MetaCopyWith<$Res>(_self.meta, (value) {
    return _then(_self.copyWith(meta: value));
  });
}
}


/// Adds pattern-matching-related methods to [AnalysisResult].
extension AnalysisResultPatterns on AnalysisResult {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _AnalysisResult value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _AnalysisResult() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _AnalysisResult value)  $default,){
final _that = this;
switch (_that) {
case _AnalysisResult():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _AnalysisResult value)?  $default,){
final _that = this;
switch (_that) {
case _AnalysisResult() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String? vision,  String? ocr,  List<Candidate> candidates,  Decision? decision,  Meta meta)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _AnalysisResult() when $default != null:
return $default(_that.vision,_that.ocr,_that.candidates,_that.decision,_that.meta);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String? vision,  String? ocr,  List<Candidate> candidates,  Decision? decision,  Meta meta)  $default,) {final _that = this;
switch (_that) {
case _AnalysisResult():
return $default(_that.vision,_that.ocr,_that.candidates,_that.decision,_that.meta);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String? vision,  String? ocr,  List<Candidate> candidates,  Decision? decision,  Meta meta)?  $default,) {final _that = this;
switch (_that) {
case _AnalysisResult() when $default != null:
return $default(_that.vision,_that.ocr,_that.candidates,_that.decision,_that.meta);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _AnalysisResult implements AnalysisResult {
  const _AnalysisResult({this.vision, this.ocr,  List<Candidate> candidates = const [], this.decision, this.meta = const Meta()}): _candidates = candidates;
  factory _AnalysisResult.fromJson(Map<String, dynamic> json) => _$AnalysisResultFromJson(json);

/// Légende générée par le moteur de vision
@override final  String? vision;
/// Texte extrait par l'OCR
@override final  String? ocr;
/// Liste des candidats identifiés
 final  List<Candidate> _candidates;
/// Liste des candidats identifiés
@override@JsonKey() List<Candidate> get candidates {
  if (_candidates is EqualUnmodifiableListView) return _candidates;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableListView(_candidates);
}

/// Décision finale de l'analyse
@override final  Decision? decision;
/// Métadonnées de l'analyse
@override@JsonKey() final  Meta meta;

/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$AnalysisResultCopyWith<_AnalysisResult> get copyWith => __$AnalysisResultCopyWithImpl<_AnalysisResult>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$AnalysisResultToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _AnalysisResult&&(identical(other.vision, vision) || other.vision == vision)&&(identical(other.ocr, ocr) || other.ocr == ocr)&&const DeepCollectionEquality().equals(other.candidates, _candidates)&&(identical(other.decision, decision) || other.decision == decision)&&(identical(other.meta, meta) || other.meta == meta));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,vision,ocr,const DeepCollectionEquality().hash(_candidates),decision,meta);
}

@override
String toString() {
    return 'AnalysisResult(vision: $vision, ocr: $ocr, candidates: $candidates, decision: $decision, meta: $meta)';
}


}

/// @nodoc
abstract mixin class _$AnalysisResultCopyWith<$Res> implements $AnalysisResultCopyWith<$Res> {
  factory _$AnalysisResultCopyWith(_AnalysisResult value, $Res Function(_AnalysisResult) _then) = __$AnalysisResultCopyWithImpl;
@override @useResult
$Res call({
 String? vision, String? ocr, List<Candidate> candidates, Decision? decision, Meta meta
});


@override $DecisionCopyWith<$Res>? get decision;@override $MetaCopyWith<$Res> get meta;

}
/// @nodoc
class __$AnalysisResultCopyWithImpl<$Res>
    implements _$AnalysisResultCopyWith<$Res> {
  __$AnalysisResultCopyWithImpl(this._self, this._then);

  final _AnalysisResult _self;
  final $Res Function(_AnalysisResult) _then;

/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? vision = freezed,Object? ocr = freezed,Object? candidates = null,Object? decision = freezed,Object? meta = null,}) {
  return _then(_AnalysisResult(
vision: freezed == vision ? _self.vision : vision // ignore: cast_nullable_to_non_nullable
as String?,ocr: freezed == ocr ? _self.ocr : ocr // ignore: cast_nullable_to_non_nullable
as String?,candidates: null == candidates ? _self._candidates : candidates // ignore: cast_nullable_to_non_nullable
as List<Candidate>,decision: freezed == decision ? _self.decision : decision // ignore: cast_nullable_to_non_nullable
as Decision?,meta: null == meta ? _self.meta : meta // ignore: cast_nullable_to_non_nullable
as Meta,
  ));
}

/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$DecisionCopyWith<$Res>? get decision {
    if (_self.decision == null) {
    return null;
  }

  return $DecisionCopyWith<$Res>(_self.decision!, (value) {
    return _then(_self.copyWith(decision: value));
  });
}/// Create a copy of AnalysisResult
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$MetaCopyWith<$Res> get meta {
  
  return $MetaCopyWith<$Res>(_self.meta, (value) {
    return _then(_self.copyWith(meta: value));
  });
}
}


/// @nodoc
mixin _$Candidate {

/// Nom du candidat
 String? get name;/// Catégorie
 String? get category;/// Marque
 String? get brand;/// Score de correspondance (0.0 - 1.0)
 double? get score;/// Niveau de confiance (0.0 - 1.0)
 double? get confidence;/// Caractéristiques
 Map<String, String> get features;/// Référence catalogue
 String? get reference;
/// Create a copy of Candidate
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$CandidateCopyWith<Candidate> get copyWith => _$CandidateCopyWithImpl<Candidate>(this as Candidate, _$identity);

  /// Serializes this Candidate to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as Candidate;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is Candidate&&(identical(other.name, _this.name) || other.name == _this.name)&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.brand, _this.brand) || other.brand == _this.brand)&&(identical(other.score, _this.score) || other.score == _this.score)&&(identical(other.confidence, _this.confidence) || other.confidence == _this.confidence)&&const DeepCollectionEquality().equals(other.features, _this.features)&&(identical(other.reference, _this.reference) || other.reference == _this.reference));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as Candidate;
  return Object.hash(runtimeType,_this.name,_this.category,_this.brand,_this.score,_this.confidence,const DeepCollectionEquality().hash(_this.features),_this.reference);
}

@override
String toString() {
  final _this = this as Candidate;
  return 'Candidate(name: ${_this.name}, category: ${_this.category}, brand: ${_this.brand}, score: ${_this.score}, confidence: ${_this.confidence}, features: ${_this.features}, reference: ${_this.reference})';
}


}

/// @nodoc
abstract mixin class $CandidateCopyWith<$Res>  {
  factory $CandidateCopyWith(Candidate value, $Res Function(Candidate) _then) = _$CandidateCopyWithImpl;
@useResult
$Res call({
 String? name, String? category, String? brand, double? score, double? confidence, Map<String, String> features, String? reference
});




}
/// @nodoc
class _$CandidateCopyWithImpl<$Res>
    implements $CandidateCopyWith<$Res> {
  _$CandidateCopyWithImpl(this._self, this._then);

  final Candidate _self;
  final $Res Function(Candidate) _then;

/// Create a copy of Candidate
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? name = freezed,Object? category = freezed,Object? brand = freezed,Object? score = freezed,Object? confidence = freezed,Object? features = null,Object? reference = freezed,}) {
  return _then(Candidate(
name: freezed == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String?,category: freezed == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String?,brand: freezed == brand ? _self.brand : brand // ignore: cast_nullable_to_non_nullable
as String?,score: freezed == score ? _self.score : score // ignore: cast_nullable_to_non_nullable
as double?,confidence: freezed == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double?,features: null == features ? _self.features : features // ignore: cast_nullable_to_non_nullable
as Map<String, String>,reference: freezed == reference ? _self.reference : reference // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}

}


/// Adds pattern-matching-related methods to [Candidate].
extension CandidatePatterns on Candidate {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _Candidate value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _Candidate() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _Candidate value)  $default,){
final _that = this;
switch (_that) {
case _Candidate():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _Candidate value)?  $default,){
final _that = this;
switch (_that) {
case _Candidate() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String? name,  String? category,  String? brand,  double? score,  double? confidence,  Map<String, String> features,  String? reference)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _Candidate() when $default != null:
return $default(_that.name,_that.category,_that.brand,_that.score,_that.confidence,_that.features,_that.reference);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String? name,  String? category,  String? brand,  double? score,  double? confidence,  Map<String, String> features,  String? reference)  $default,) {final _that = this;
switch (_that) {
case _Candidate():
return $default(_that.name,_that.category,_that.brand,_that.score,_that.confidence,_that.features,_that.reference);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String? name,  String? category,  String? brand,  double? score,  double? confidence,  Map<String, String> features,  String? reference)?  $default,) {final _that = this;
switch (_that) {
case _Candidate() when $default != null:
return $default(_that.name,_that.category,_that.brand,_that.score,_that.confidence,_that.features,_that.reference);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _Candidate implements Candidate {
  const _Candidate({this.name, this.category, this.brand, this.score, this.confidence,  Map<String, String> features = const {}, this.reference}): _features = features;
  factory _Candidate.fromJson(Map<String, dynamic> json) => _$CandidateFromJson(json);

/// Nom du candidat
@override final  String? name;
/// Catégorie
@override final  String? category;
/// Marque
@override final  String? brand;
/// Score de correspondance (0.0 - 1.0)
@override final  double? score;
/// Niveau de confiance (0.0 - 1.0)
@override final  double? confidence;
/// Caractéristiques
 final  Map<String, String> _features;
/// Caractéristiques
@override@JsonKey() Map<String, String> get features {
  if (_features is EqualUnmodifiableMapView) return _features;
  // ignore: implicit_dynamic_type
  return EqualUnmodifiableMapView(_features);
}

/// Référence catalogue
@override final  String? reference;

/// Create a copy of Candidate
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$CandidateCopyWith<_Candidate> get copyWith => __$CandidateCopyWithImpl<_Candidate>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$CandidateToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _Candidate&&(identical(other.name, name) || other.name == name)&&(identical(other.category, category) || other.category == category)&&(identical(other.brand, brand) || other.brand == brand)&&(identical(other.score, score) || other.score == score)&&(identical(other.confidence, confidence) || other.confidence == confidence)&&const DeepCollectionEquality().equals(other.features, _features)&&(identical(other.reference, reference) || other.reference == reference));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,name,category,brand,score,confidence,const DeepCollectionEquality().hash(_features),reference);
}

@override
String toString() {
    return 'Candidate(name: $name, category: $category, brand: $brand, score: $score, confidence: $confidence, features: $features, reference: $reference)';
}


}

/// @nodoc
abstract mixin class _$CandidateCopyWith<$Res> implements $CandidateCopyWith<$Res> {
  factory _$CandidateCopyWith(_Candidate value, $Res Function(_Candidate) _then) = __$CandidateCopyWithImpl;
@override @useResult
$Res call({
 String? name, String? category, String? brand, double? score, double? confidence, Map<String, String> features, String? reference
});




}
/// @nodoc
class __$CandidateCopyWithImpl<$Res>
    implements _$CandidateCopyWith<$Res> {
  __$CandidateCopyWithImpl(this._self, this._then);

  final _Candidate _self;
  final $Res Function(_Candidate) _then;

/// Create a copy of Candidate
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? name = freezed,Object? category = freezed,Object? brand = freezed,Object? score = freezed,Object? confidence = freezed,Object? features = null,Object? reference = freezed,}) {
  return _then(_Candidate(
name: freezed == name ? _self.name : name // ignore: cast_nullable_to_non_nullable
as String?,category: freezed == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String?,brand: freezed == brand ? _self.brand : brand // ignore: cast_nullable_to_non_nullable
as String?,score: freezed == score ? _self.score : score // ignore: cast_nullable_to_non_nullable
as double?,confidence: freezed == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double?,features: null == features ? _self._features : features // ignore: cast_nullable_to_non_nullable
as Map<String, String>,reference: freezed == reference ? _self.reference : reference // ignore: cast_nullable_to_non_nullable
as String?,
  ));
}


}


/// @nodoc
mixin _$Decision {

/// Catégorie finale
 String? get category;/// Sous-catégorie
 String? get subcategory;/// Confiance de la décision (0.0 - 1.0)
 double? get confidence;/// Explication de la décision
 String? get explanation;/// Référence tarifaire
 String? get reference;/// Origine de la décision
 String? get origin;/// Niveau de preuve (1, 2, 3)
 int? get evidenceLevel;
/// Create a copy of Decision
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$DecisionCopyWith<Decision> get copyWith => _$DecisionCopyWithImpl<Decision>(this as Decision, _$identity);

  /// Serializes this Decision to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as Decision;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is Decision&&(identical(other.category, _this.category) || other.category == _this.category)&&(identical(other.subcategory, _this.subcategory) || other.subcategory == _this.subcategory)&&(identical(other.confidence, _this.confidence) || other.confidence == _this.confidence)&&(identical(other.explanation, _this.explanation) || other.explanation == _this.explanation)&&(identical(other.reference, _this.reference) || other.reference == _this.reference)&&(identical(other.origin, _this.origin) || other.origin == _this.origin)&&(identical(other.evidenceLevel, _this.evidenceLevel) || other.evidenceLevel == _this.evidenceLevel));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as Decision;
  return Object.hash(runtimeType,_this.category,_this.subcategory,_this.confidence,_this.explanation,_this.reference,_this.origin,_this.evidenceLevel);
}

@override
String toString() {
  final _this = this as Decision;
  return 'Decision(category: ${_this.category}, subcategory: ${_this.subcategory}, confidence: ${_this.confidence}, explanation: ${_this.explanation}, reference: ${_this.reference}, origin: ${_this.origin}, evidenceLevel: ${_this.evidenceLevel})';
}


}

/// @nodoc
abstract mixin class $DecisionCopyWith<$Res>  {
  factory $DecisionCopyWith(Decision value, $Res Function(Decision) _then) = _$DecisionCopyWithImpl;
@useResult
$Res call({
 String? category, String? subcategory, double? confidence, String? explanation, String? reference, String? origin, int? evidenceLevel
});




}
/// @nodoc
class _$DecisionCopyWithImpl<$Res>
    implements $DecisionCopyWith<$Res> {
  _$DecisionCopyWithImpl(this._self, this._then);

  final Decision _self;
  final $Res Function(Decision) _then;

/// Create a copy of Decision
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? category = freezed,Object? subcategory = freezed,Object? confidence = freezed,Object? explanation = freezed,Object? reference = freezed,Object? origin = freezed,Object? evidenceLevel = freezed,}) {
  return _then(Decision(
category: freezed == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String?,subcategory: freezed == subcategory ? _self.subcategory : subcategory // ignore: cast_nullable_to_non_nullable
as String?,confidence: freezed == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double?,explanation: freezed == explanation ? _self.explanation : explanation // ignore: cast_nullable_to_non_nullable
as String?,reference: freezed == reference ? _self.reference : reference // ignore: cast_nullable_to_non_nullable
as String?,origin: freezed == origin ? _self.origin : origin // ignore: cast_nullable_to_non_nullable
as String?,evidenceLevel: freezed == evidenceLevel ? _self.evidenceLevel : evidenceLevel // ignore: cast_nullable_to_non_nullable
as int?,
  ));
}

}


/// Adds pattern-matching-related methods to [Decision].
extension DecisionPatterns on Decision {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _Decision value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _Decision() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _Decision value)  $default,){
final _that = this;
switch (_that) {
case _Decision():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _Decision value)?  $default,){
final _that = this;
switch (_that) {
case _Decision() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String? category,  String? subcategory,  double? confidence,  String? explanation,  String? reference,  String? origin,  int? evidenceLevel)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _Decision() when $default != null:
return $default(_that.category,_that.subcategory,_that.confidence,_that.explanation,_that.reference,_that.origin,_that.evidenceLevel);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String? category,  String? subcategory,  double? confidence,  String? explanation,  String? reference,  String? origin,  int? evidenceLevel)  $default,) {final _that = this;
switch (_that) {
case _Decision():
return $default(_that.category,_that.subcategory,_that.confidence,_that.explanation,_that.reference,_that.origin,_that.evidenceLevel);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String? category,  String? subcategory,  double? confidence,  String? explanation,  String? reference,  String? origin,  int? evidenceLevel)?  $default,) {final _that = this;
switch (_that) {
case _Decision() when $default != null:
return $default(_that.category,_that.subcategory,_that.confidence,_that.explanation,_that.reference,_that.origin,_that.evidenceLevel);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _Decision implements Decision {
  const _Decision({this.category, this.subcategory, this.confidence, this.explanation, this.reference, this.origin, this.evidenceLevel});
  factory _Decision.fromJson(Map<String, dynamic> json) => _$DecisionFromJson(json);

/// Catégorie finale
@override final  String? category;
/// Sous-catégorie
@override final  String? subcategory;
/// Confiance de la décision (0.0 - 1.0)
@override final  double? confidence;
/// Explication de la décision
@override final  String? explanation;
/// Référence tarifaire
@override final  String? reference;
/// Origine de la décision
@override final  String? origin;
/// Niveau de preuve (1, 2, 3)
@override final  int? evidenceLevel;

/// Create a copy of Decision
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$DecisionCopyWith<_Decision> get copyWith => __$DecisionCopyWithImpl<_Decision>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$DecisionToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _Decision&&(identical(other.category, category) || other.category == category)&&(identical(other.subcategory, subcategory) || other.subcategory == subcategory)&&(identical(other.confidence, confidence) || other.confidence == confidence)&&(identical(other.explanation, explanation) || other.explanation == explanation)&&(identical(other.reference, reference) || other.reference == reference)&&(identical(other.origin, origin) || other.origin == origin)&&(identical(other.evidenceLevel, evidenceLevel) || other.evidenceLevel == evidenceLevel));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,category,subcategory,confidence,explanation,reference,origin,evidenceLevel);
}

@override
String toString() {
    return 'Decision(category: $category, subcategory: $subcategory, confidence: $confidence, explanation: $explanation, reference: $reference, origin: $origin, evidenceLevel: $evidenceLevel)';
}


}

/// @nodoc
abstract mixin class _$DecisionCopyWith<$Res> implements $DecisionCopyWith<$Res> {
  factory _$DecisionCopyWith(_Decision value, $Res Function(_Decision) _then) = __$DecisionCopyWithImpl;
@override @useResult
$Res call({
 String? category, String? subcategory, double? confidence, String? explanation, String? reference, String? origin, int? evidenceLevel
});




}
/// @nodoc
class __$DecisionCopyWithImpl<$Res>
    implements _$DecisionCopyWith<$Res> {
  __$DecisionCopyWithImpl(this._self, this._then);

  final _Decision _self;
  final $Res Function(_Decision) _then;

/// Create a copy of Decision
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? category = freezed,Object? subcategory = freezed,Object? confidence = freezed,Object? explanation = freezed,Object? reference = freezed,Object? origin = freezed,Object? evidenceLevel = freezed,}) {
  return _then(_Decision(
category: freezed == category ? _self.category : category // ignore: cast_nullable_to_non_nullable
as String?,subcategory: freezed == subcategory ? _self.subcategory : subcategory // ignore: cast_nullable_to_non_nullable
as String?,confidence: freezed == confidence ? _self.confidence : confidence // ignore: cast_nullable_to_non_nullable
as double?,explanation: freezed == explanation ? _self.explanation : explanation // ignore: cast_nullable_to_non_nullable
as String?,reference: freezed == reference ? _self.reference : reference // ignore: cast_nullable_to_non_nullable
as String?,origin: freezed == origin ? _self.origin : origin // ignore: cast_nullable_to_non_nullable
as String?,evidenceLevel: freezed == evidenceLevel ? _self.evidenceLevel : evidenceLevel // ignore: cast_nullable_to_non_nullable
as int?,
  ));
}


}


/// @nodoc
mixin _$Meta {

/// Moteur de vision utilisé
 String? get visionEngineUsed;/// Moteur OCR utilisé
 String? get ocrEngineUsed;/// Avertissement de fallback pour la vision
 String? get visionFallbackWarning;/// Avertissement de fallback pour l'OCR
 String? get ocrFallbackWarning;/// Temps d'exécution (secondes)
 double? get processingTime;/// Date de l'analyse
 String? get timestamp;/// Nombre d'images analysées
 int? get nbImagesAnalyzed;/// Nombre d'images non évaluées
 int? get nbImagesNonEvaluees;/// Suivi des coûts
 CostTracking? get suiviCouts;
/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$MetaCopyWith<Meta> get copyWith => _$MetaCopyWithImpl<Meta>(this as Meta, _$identity);

  /// Serializes this Meta to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as Meta;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is Meta&&(identical(other.visionEngineUsed, _this.visionEngineUsed) || other.visionEngineUsed == _this.visionEngineUsed)&&(identical(other.ocrEngineUsed, _this.ocrEngineUsed) || other.ocrEngineUsed == _this.ocrEngineUsed)&&(identical(other.visionFallbackWarning, _this.visionFallbackWarning) || other.visionFallbackWarning == _this.visionFallbackWarning)&&(identical(other.ocrFallbackWarning, _this.ocrFallbackWarning) || other.ocrFallbackWarning == _this.ocrFallbackWarning)&&(identical(other.processingTime, _this.processingTime) || other.processingTime == _this.processingTime)&&(identical(other.timestamp, _this.timestamp) || other.timestamp == _this.timestamp)&&(identical(other.nbImagesAnalyzed, _this.nbImagesAnalyzed) || other.nbImagesAnalyzed == _this.nbImagesAnalyzed)&&(identical(other.nbImagesNonEvaluees, _this.nbImagesNonEvaluees) || other.nbImagesNonEvaluees == _this.nbImagesNonEvaluees)&&(identical(other.suiviCouts, _this.suiviCouts) || other.suiviCouts == _this.suiviCouts));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as Meta;
  return Object.hash(runtimeType,_this.visionEngineUsed,_this.ocrEngineUsed,_this.visionFallbackWarning,_this.ocrFallbackWarning,_this.processingTime,_this.timestamp,_this.nbImagesAnalyzed,_this.nbImagesNonEvaluees,_this.suiviCouts);
}

@override
String toString() {
  final _this = this as Meta;
  return 'Meta(visionEngineUsed: ${_this.visionEngineUsed}, ocrEngineUsed: ${_this.ocrEngineUsed}, visionFallbackWarning: ${_this.visionFallbackWarning}, ocrFallbackWarning: ${_this.ocrFallbackWarning}, processingTime: ${_this.processingTime}, timestamp: ${_this.timestamp}, nbImagesAnalyzed: ${_this.nbImagesAnalyzed}, nbImagesNonEvaluees: ${_this.nbImagesNonEvaluees}, suiviCouts: ${_this.suiviCouts})';
}


}

/// @nodoc
abstract mixin class $MetaCopyWith<$Res>  {
  factory $MetaCopyWith(Meta value, $Res Function(Meta) _then) = _$MetaCopyWithImpl;
@useResult
$Res call({
 String? visionEngineUsed, String? ocrEngineUsed, String? visionFallbackWarning, String? ocrFallbackWarning, double? processingTime, String? timestamp, int? nbImagesAnalyzed, int? nbImagesNonEvaluees, CostTracking? suiviCouts
});


$CostTrackingCopyWith<$Res>? get suiviCouts;

}
/// @nodoc
class _$MetaCopyWithImpl<$Res>
    implements $MetaCopyWith<$Res> {
  _$MetaCopyWithImpl(this._self, this._then);

  final Meta _self;
  final $Res Function(Meta) _then;

/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? visionEngineUsed = freezed,Object? ocrEngineUsed = freezed,Object? visionFallbackWarning = freezed,Object? ocrFallbackWarning = freezed,Object? processingTime = freezed,Object? timestamp = freezed,Object? nbImagesAnalyzed = freezed,Object? nbImagesNonEvaluees = freezed,Object? suiviCouts = freezed,}) {
  return _then(Meta(
visionEngineUsed: freezed == visionEngineUsed ? _self.visionEngineUsed : visionEngineUsed // ignore: cast_nullable_to_non_nullable
as String?,ocrEngineUsed: freezed == ocrEngineUsed ? _self.ocrEngineUsed : ocrEngineUsed // ignore: cast_nullable_to_non_nullable
as String?,visionFallbackWarning: freezed == visionFallbackWarning ? _self.visionFallbackWarning : visionFallbackWarning // ignore: cast_nullable_to_non_nullable
as String?,ocrFallbackWarning: freezed == ocrFallbackWarning ? _self.ocrFallbackWarning : ocrFallbackWarning // ignore: cast_nullable_to_non_nullable
as String?,processingTime: freezed == processingTime ? _self.processingTime : processingTime // ignore: cast_nullable_to_non_nullable
as double?,timestamp: freezed == timestamp ? _self.timestamp : timestamp // ignore: cast_nullable_to_non_nullable
as String?,nbImagesAnalyzed: freezed == nbImagesAnalyzed ? _self.nbImagesAnalyzed : nbImagesAnalyzed // ignore: cast_nullable_to_non_nullable
as int?,nbImagesNonEvaluees: freezed == nbImagesNonEvaluees ? _self.nbImagesNonEvaluees : nbImagesNonEvaluees // ignore: cast_nullable_to_non_nullable
as int?,suiviCouts: freezed == suiviCouts ? _self.suiviCouts : suiviCouts // ignore: cast_nullable_to_non_nullable
as CostTracking?,
  ));
}
/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$CostTrackingCopyWith<$Res>? get suiviCouts {
    if (_self.suiviCouts == null) {
    return null;
  }

  return $CostTrackingCopyWith<$Res>(_self.suiviCouts!, (value) {
    return _then(_self.copyWith(suiviCouts: value));
  });
}
}


/// Adds pattern-matching-related methods to [Meta].
extension MetaPatterns on Meta {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _Meta value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _Meta() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _Meta value)  $default,){
final _that = this;
switch (_that) {
case _Meta():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _Meta value)?  $default,){
final _that = this;
switch (_that) {
case _Meta() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( String? visionEngineUsed,  String? ocrEngineUsed,  String? visionFallbackWarning,  String? ocrFallbackWarning,  double? processingTime,  String? timestamp,  int? nbImagesAnalyzed,  int? nbImagesNonEvaluees,  CostTracking? suiviCouts)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _Meta() when $default != null:
return $default(_that.visionEngineUsed,_that.ocrEngineUsed,_that.visionFallbackWarning,_that.ocrFallbackWarning,_that.processingTime,_that.timestamp,_that.nbImagesAnalyzed,_that.nbImagesNonEvaluees,_that.suiviCouts);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( String? visionEngineUsed,  String? ocrEngineUsed,  String? visionFallbackWarning,  String? ocrFallbackWarning,  double? processingTime,  String? timestamp,  int? nbImagesAnalyzed,  int? nbImagesNonEvaluees,  CostTracking? suiviCouts)  $default,) {final _that = this;
switch (_that) {
case _Meta():
return $default(_that.visionEngineUsed,_that.ocrEngineUsed,_that.visionFallbackWarning,_that.ocrFallbackWarning,_that.processingTime,_that.timestamp,_that.nbImagesAnalyzed,_that.nbImagesNonEvaluees,_that.suiviCouts);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( String? visionEngineUsed,  String? ocrEngineUsed,  String? visionFallbackWarning,  String? ocrFallbackWarning,  double? processingTime,  String? timestamp,  int? nbImagesAnalyzed,  int? nbImagesNonEvaluees,  CostTracking? suiviCouts)?  $default,) {final _that = this;
switch (_that) {
case _Meta() when $default != null:
return $default(_that.visionEngineUsed,_that.ocrEngineUsed,_that.visionFallbackWarning,_that.ocrFallbackWarning,_that.processingTime,_that.timestamp,_that.nbImagesAnalyzed,_that.nbImagesNonEvaluees,_that.suiviCouts);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _Meta implements Meta {
  const _Meta({this.visionEngineUsed, this.ocrEngineUsed, this.visionFallbackWarning, this.ocrFallbackWarning, this.processingTime, this.timestamp, this.nbImagesAnalyzed, this.nbImagesNonEvaluees, this.suiviCouts});
  factory _Meta.fromJson(Map<String, dynamic> json) => _$MetaFromJson(json);

/// Moteur de vision utilisé
@override final  String? visionEngineUsed;
/// Moteur OCR utilisé
@override final  String? ocrEngineUsed;
/// Avertissement de fallback pour la vision
@override final  String? visionFallbackWarning;
/// Avertissement de fallback pour l'OCR
@override final  String? ocrFallbackWarning;
/// Temps d'exécution (secondes)
@override final  double? processingTime;
/// Date de l'analyse
@override final  String? timestamp;
/// Nombre d'images analysées
@override final  int? nbImagesAnalyzed;
/// Nombre d'images non évaluées
@override final  int? nbImagesNonEvaluees;
/// Suivi des coûts
@override final  CostTracking? suiviCouts;

/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$MetaCopyWith<_Meta> get copyWith => __$MetaCopyWithImpl<_Meta>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$MetaToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _Meta&&(identical(other.visionEngineUsed, visionEngineUsed) || other.visionEngineUsed == visionEngineUsed)&&(identical(other.ocrEngineUsed, ocrEngineUsed) || other.ocrEngineUsed == ocrEngineUsed)&&(identical(other.visionFallbackWarning, visionFallbackWarning) || other.visionFallbackWarning == visionFallbackWarning)&&(identical(other.ocrFallbackWarning, ocrFallbackWarning) || other.ocrFallbackWarning == ocrFallbackWarning)&&(identical(other.processingTime, processingTime) || other.processingTime == processingTime)&&(identical(other.timestamp, timestamp) || other.timestamp == timestamp)&&(identical(other.nbImagesAnalyzed, nbImagesAnalyzed) || other.nbImagesAnalyzed == nbImagesAnalyzed)&&(identical(other.nbImagesNonEvaluees, nbImagesNonEvaluees) || other.nbImagesNonEvaluees == nbImagesNonEvaluees)&&(identical(other.suiviCouts, suiviCouts) || other.suiviCouts == suiviCouts));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,visionEngineUsed,ocrEngineUsed,visionFallbackWarning,ocrFallbackWarning,processingTime,timestamp,nbImagesAnalyzed,nbImagesNonEvaluees,suiviCouts);
}

@override
String toString() {
    return 'Meta(visionEngineUsed: $visionEngineUsed, ocrEngineUsed: $ocrEngineUsed, visionFallbackWarning: $visionFallbackWarning, ocrFallbackWarning: $ocrFallbackWarning, processingTime: $processingTime, timestamp: $timestamp, nbImagesAnalyzed: $nbImagesAnalyzed, nbImagesNonEvaluees: $nbImagesNonEvaluees, suiviCouts: $suiviCouts)';
}


}

/// @nodoc
abstract mixin class _$MetaCopyWith<$Res> implements $MetaCopyWith<$Res> {
  factory _$MetaCopyWith(_Meta value, $Res Function(_Meta) _then) = __$MetaCopyWithImpl;
@override @useResult
$Res call({
 String? visionEngineUsed, String? ocrEngineUsed, String? visionFallbackWarning, String? ocrFallbackWarning, double? processingTime, String? timestamp, int? nbImagesAnalyzed, int? nbImagesNonEvaluees, CostTracking? suiviCouts
});


@override $CostTrackingCopyWith<$Res>? get suiviCouts;

}
/// @nodoc
class __$MetaCopyWithImpl<$Res>
    implements _$MetaCopyWith<$Res> {
  __$MetaCopyWithImpl(this._self, this._then);

  final _Meta _self;
  final $Res Function(_Meta) _then;

/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? visionEngineUsed = freezed,Object? ocrEngineUsed = freezed,Object? visionFallbackWarning = freezed,Object? ocrFallbackWarning = freezed,Object? processingTime = freezed,Object? timestamp = freezed,Object? nbImagesAnalyzed = freezed,Object? nbImagesNonEvaluees = freezed,Object? suiviCouts = freezed,}) {
  return _then(_Meta(
visionEngineUsed: freezed == visionEngineUsed ? _self.visionEngineUsed : visionEngineUsed // ignore: cast_nullable_to_non_nullable
as String?,ocrEngineUsed: freezed == ocrEngineUsed ? _self.ocrEngineUsed : ocrEngineUsed // ignore: cast_nullable_to_non_nullable
as String?,visionFallbackWarning: freezed == visionFallbackWarning ? _self.visionFallbackWarning : visionFallbackWarning // ignore: cast_nullable_to_non_nullable
as String?,ocrFallbackWarning: freezed == ocrFallbackWarning ? _self.ocrFallbackWarning : ocrFallbackWarning // ignore: cast_nullable_to_non_nullable
as String?,processingTime: freezed == processingTime ? _self.processingTime : processingTime // ignore: cast_nullable_to_non_nullable
as double?,timestamp: freezed == timestamp ? _self.timestamp : timestamp // ignore: cast_nullable_to_non_nullable
as String?,nbImagesAnalyzed: freezed == nbImagesAnalyzed ? _self.nbImagesAnalyzed : nbImagesAnalyzed // ignore: cast_nullable_to_non_nullable
as int?,nbImagesNonEvaluees: freezed == nbImagesNonEvaluees ? _self.nbImagesNonEvaluees : nbImagesNonEvaluees // ignore: cast_nullable_to_non_nullable
as int?,suiviCouts: freezed == suiviCouts ? _self.suiviCouts : suiviCouts // ignore: cast_nullable_to_non_nullable
as CostTracking?,
  ));
}

/// Create a copy of Meta
/// with the given fields replaced by the non-null parameter values.
@override
@pragma('vm:prefer-inline')
$CostTrackingCopyWith<$Res>? get suiviCouts {
    if (_self.suiviCouts == null) {
    return null;
  }

  return $CostTrackingCopyWith<$Res>(_self.suiviCouts!, (value) {
    return _then(_self.copyWith(suiviCouts: value));
  });
}
}


/// @nodoc
mixin _$CostTracking {

/// Nombre d'appels vision
 int get visionCalls;/// Nombre d'appels OCR
 int get ocrCalls;/// Nombre de requêtes web
 int get webRequests;/// Nombre d'images web évaluées
 int get webImagesEvaluated;/// Nombre d'appels LLM
 int get llmCalls;/// Coût estimé
 double? get coutEstime;
/// Create a copy of CostTracking
/// with the given fields replaced by the non-null parameter values.
@JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
$CostTrackingCopyWith<CostTracking> get copyWith => _$CostTrackingCopyWithImpl<CostTracking>(this as CostTracking, _$identity);

  /// Serializes this CostTracking to a JSON map.
  Map<String, dynamic> toJson();


@override
bool operator ==(Object other) {
  final _this = this as CostTracking;
  return identical(this, other) || (other.runtimeType == runtimeType&&other is CostTracking&&(identical(other.visionCalls, _this.visionCalls) || other.visionCalls == _this.visionCalls)&&(identical(other.ocrCalls, _this.ocrCalls) || other.ocrCalls == _this.ocrCalls)&&(identical(other.webRequests, _this.webRequests) || other.webRequests == _this.webRequests)&&(identical(other.webImagesEvaluated, _this.webImagesEvaluated) || other.webImagesEvaluated == _this.webImagesEvaluated)&&(identical(other.llmCalls, _this.llmCalls) || other.llmCalls == _this.llmCalls)&&(identical(other.coutEstime, _this.coutEstime) || other.coutEstime == _this.coutEstime));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
  final _this = this as CostTracking;
  return Object.hash(runtimeType,_this.visionCalls,_this.ocrCalls,_this.webRequests,_this.webImagesEvaluated,_this.llmCalls,_this.coutEstime);
}

@override
String toString() {
  final _this = this as CostTracking;
  return 'CostTracking(visionCalls: ${_this.visionCalls}, ocrCalls: ${_this.ocrCalls}, webRequests: ${_this.webRequests}, webImagesEvaluated: ${_this.webImagesEvaluated}, llmCalls: ${_this.llmCalls}, coutEstime: ${_this.coutEstime})';
}


}

/// @nodoc
abstract mixin class $CostTrackingCopyWith<$Res>  {
  factory $CostTrackingCopyWith(CostTracking value, $Res Function(CostTracking) _then) = _$CostTrackingCopyWithImpl;
@useResult
$Res call({
 int visionCalls, int ocrCalls, int webRequests, int webImagesEvaluated, int llmCalls, double? coutEstime
});




}
/// @nodoc
class _$CostTrackingCopyWithImpl<$Res>
    implements $CostTrackingCopyWith<$Res> {
  _$CostTrackingCopyWithImpl(this._self, this._then);

  final CostTracking _self;
  final $Res Function(CostTracking) _then;

/// Create a copy of CostTracking
/// with the given fields replaced by the non-null parameter values.
@pragma('vm:prefer-inline') @override $Res call({Object? visionCalls = null,Object? ocrCalls = null,Object? webRequests = null,Object? webImagesEvaluated = null,Object? llmCalls = null,Object? coutEstime = freezed,}) {
  return _then(CostTracking(
visionCalls: null == visionCalls ? _self.visionCalls : visionCalls // ignore: cast_nullable_to_non_nullable
as int,ocrCalls: null == ocrCalls ? _self.ocrCalls : ocrCalls // ignore: cast_nullable_to_non_nullable
as int,webRequests: null == webRequests ? _self.webRequests : webRequests // ignore: cast_nullable_to_non_nullable
as int,webImagesEvaluated: null == webImagesEvaluated ? _self.webImagesEvaluated : webImagesEvaluated // ignore: cast_nullable_to_non_nullable
as int,llmCalls: null == llmCalls ? _self.llmCalls : llmCalls // ignore: cast_nullable_to_non_nullable
as int,coutEstime: freezed == coutEstime ? _self.coutEstime : coutEstime // ignore: cast_nullable_to_non_nullable
as double?,
  ));
}

}


/// Adds pattern-matching-related methods to [CostTracking].
extension CostTrackingPatterns on CostTracking {
/// A variant of `map` that fallback to returning `orElse`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeMap<TResult extends Object?>(TResult Function( _CostTracking value)?  $default,{required TResult orElse(),}){
final _that = this;
switch (_that) {
case _CostTracking() when $default != null:
return $default(_that);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// Callbacks receives the raw object, upcasted.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case final Subclass2 value:
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult map<TResult extends Object?>(TResult Function( _CostTracking value)  $default,){
final _that = this;
switch (_that) {
case _CostTracking():
return $default(_that);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `map` that fallback to returning `null`.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case final Subclass value:
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? mapOrNull<TResult extends Object?>(TResult? Function( _CostTracking value)?  $default,){
final _that = this;
switch (_that) {
case _CostTracking() when $default != null:
return $default(_that);case _:
  return null;

}
}
/// A variant of `when` that fallback to an `orElse` callback.
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return orElse();
/// }
/// ```

@optionalTypeArgs TResult maybeWhen<TResult extends Object?>(TResult Function( int visionCalls,  int ocrCalls,  int webRequests,  int webImagesEvaluated,  int llmCalls,  double? coutEstime)?  $default,{required TResult orElse(),}) {final _that = this;
switch (_that) {
case _CostTracking() when $default != null:
return $default(_that.visionCalls,_that.ocrCalls,_that.webRequests,_that.webImagesEvaluated,_that.llmCalls,_that.coutEstime);case _:
  return orElse();

}
}
/// A `switch`-like method, using callbacks.
///
/// As opposed to `map`, this offers destructuring.
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case Subclass2(:final field2):
///     return ...;
/// }
/// ```

@optionalTypeArgs TResult when<TResult extends Object?>(TResult Function( int visionCalls,  int ocrCalls,  int webRequests,  int webImagesEvaluated,  int llmCalls,  double? coutEstime)  $default,) {final _that = this;
switch (_that) {
case _CostTracking():
return $default(_that.visionCalls,_that.ocrCalls,_that.webRequests,_that.webImagesEvaluated,_that.llmCalls,_that.coutEstime);case _:
  throw StateError('Unexpected subclass');

}
}
/// A variant of `when` that fallback to returning `null`
///
/// It is equivalent to doing:
/// ```dart
/// switch (sealedClass) {
///   case Subclass(:final field):
///     return ...;
///   case _:
///     return null;
/// }
/// ```

@optionalTypeArgs TResult? whenOrNull<TResult extends Object?>(TResult? Function( int visionCalls,  int ocrCalls,  int webRequests,  int webImagesEvaluated,  int llmCalls,  double? coutEstime)?  $default,) {final _that = this;
switch (_that) {
case _CostTracking() when $default != null:
return $default(_that.visionCalls,_that.ocrCalls,_that.webRequests,_that.webImagesEvaluated,_that.llmCalls,_that.coutEstime);case _:
  return null;

}
}

}

/// @nodoc
@JsonSerializable()

class _CostTracking implements CostTracking {
  const _CostTracking({this.visionCalls = 0, this.ocrCalls = 0, this.webRequests = 0, this.webImagesEvaluated = 0, this.llmCalls = 0, this.coutEstime});
  factory _CostTracking.fromJson(Map<String, dynamic> json) => _$CostTrackingFromJson(json);

/// Nombre d'appels vision
@override@JsonKey() final  int visionCalls;
/// Nombre d'appels OCR
@override@JsonKey() final  int ocrCalls;
/// Nombre de requêtes web
@override@JsonKey() final  int webRequests;
/// Nombre d'images web évaluées
@override@JsonKey() final  int webImagesEvaluated;
/// Nombre d'appels LLM
@override@JsonKey() final  int llmCalls;
/// Coût estimé
@override final  double? coutEstime;

/// Create a copy of CostTracking
/// with the given fields replaced by the non-null parameter values.
@override @JsonKey(includeFromJson: false, includeToJson: false)
@pragma('vm:prefer-inline')
_$CostTrackingCopyWith<_CostTracking> get copyWith => __$CostTrackingCopyWithImpl<_CostTracking>(this, _$identity);

@override
Map<String, dynamic> toJson() {
  return _$CostTrackingToJson(this, );
}

@override
bool operator ==(Object other) {
    return identical(this, other) || (other.runtimeType == runtimeType&&other is _CostTracking&&(identical(other.visionCalls, visionCalls) || other.visionCalls == visionCalls)&&(identical(other.ocrCalls, ocrCalls) || other.ocrCalls == ocrCalls)&&(identical(other.webRequests, webRequests) || other.webRequests == webRequests)&&(identical(other.webImagesEvaluated, webImagesEvaluated) || other.webImagesEvaluated == webImagesEvaluated)&&(identical(other.llmCalls, llmCalls) || other.llmCalls == llmCalls)&&(identical(other.coutEstime, coutEstime) || other.coutEstime == coutEstime));
}

@JsonKey(includeFromJson: false, includeToJson: false)
@override
int get hashCode {
    return Object.hash(runtimeType,visionCalls,ocrCalls,webRequests,webImagesEvaluated,llmCalls,coutEstime);
}

@override
String toString() {
    return 'CostTracking(visionCalls: $visionCalls, ocrCalls: $ocrCalls, webRequests: $webRequests, webImagesEvaluated: $webImagesEvaluated, llmCalls: $llmCalls, coutEstime: $coutEstime)';
}


}

/// @nodoc
abstract mixin class _$CostTrackingCopyWith<$Res> implements $CostTrackingCopyWith<$Res> {
  factory _$CostTrackingCopyWith(_CostTracking value, $Res Function(_CostTracking) _then) = __$CostTrackingCopyWithImpl;
@override @useResult
$Res call({
 int visionCalls, int ocrCalls, int webRequests, int webImagesEvaluated, int llmCalls, double? coutEstime
});




}
/// @nodoc
class __$CostTrackingCopyWithImpl<$Res>
    implements _$CostTrackingCopyWith<$Res> {
  __$CostTrackingCopyWithImpl(this._self, this._then);

  final _CostTracking _self;
  final $Res Function(_CostTracking) _then;

/// Create a copy of CostTracking
/// with the given fields replaced by the non-null parameter values.
@override @pragma('vm:prefer-inline') $Res call({Object? visionCalls = null,Object? ocrCalls = null,Object? webRequests = null,Object? webImagesEvaluated = null,Object? llmCalls = null,Object? coutEstime = freezed,}) {
  return _then(_CostTracking(
visionCalls: null == visionCalls ? _self.visionCalls : visionCalls // ignore: cast_nullable_to_non_nullable
as int,ocrCalls: null == ocrCalls ? _self.ocrCalls : ocrCalls // ignore: cast_nullable_to_non_nullable
as int,webRequests: null == webRequests ? _self.webRequests : webRequests // ignore: cast_nullable_to_non_nullable
as int,webImagesEvaluated: null == webImagesEvaluated ? _self.webImagesEvaluated : webImagesEvaluated // ignore: cast_nullable_to_non_nullable
as int,llmCalls: null == llmCalls ? _self.llmCalls : llmCalls // ignore: cast_nullable_to_non_nullable
as int,coutEstime: freezed == coutEstime ? _self.coutEstime : coutEstime // ignore: cast_nullable_to_non_nullable
as double?,
  ));
}


}

// dart format on

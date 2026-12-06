"""Modèles SQLAlchemy de la couche sources_tarifaires.

5 tables :
- sources            : TARIC, EUR-Lex, EBTI, web + poids_juridique (1 = plus contraignant)
- nomenclature       : codes SH2/SH4/SH6/NC8/TARIC10 avec hiérarchie parent-enfant
- textes_normatifs   : RGI, notes de section/chapitre, notes explicatives (+ liaison N-N nomenclature)
- avis_classement    : BTI / décisions de classement
- mesures_taric      : droits et mesures par code
"""
from datetime import date

from sqlalchemy import (
    Boolean, Column, Date, Float, ForeignKey, Integer, String, Table, Text, UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# Table de liaison many-to-many textes_normatifs <-> nomenclature
textes_normatifs_nomenclature = Table(
    'textes_normatifs_nomenclature', Base.metadata,
    Column('texte_id', Integer, ForeignKey('textes_normatifs.id'), primary_key=True),
    Column('code_nomenclature', String(12), ForeignKey('nomenclature.code'), primary_key=True),
)


class Source(Base):
    __tablename__ = 'sources'
    id = Column(Integer, primary_key=True)
    nom = Column(String(50), unique=True, nullable=False)          # TARIC, EUR-Lex, EBTI, web
    poids_juridique = Column(Integer, nullable=False)               # 1 = le plus contraignant, 6 = indicatif
    url_origine = Column(String(500), nullable=True)

    textes = relationship('TexteNormatif', back_populates='source')
    avis = relationship('AvisClassement', back_populates='source')

    __table_args__ = (
        UniqueConstraint('nom', name='uq_sources_nom'),
    )


class Nomenclature(Base):
    __tablename__ = 'nomenclature'
    code = Column(String(12), primary_key=True)                     # ex. '6403', '6403 19 00'
    libelle = Column(Text, nullable=False)
    niveau = Column(String(8), nullable=False)                      # SH2, SH4, SH6, NC8, TARIC10
    code_parent = Column(String(12), ForeignKey('nomenclature.code'), nullable=True)
    date_debut_application = Column(Date, nullable=True)
    date_fin_application = Column(Date, nullable=True)

    parent = relationship('Nomenclature', remote_side=[code], backref='enfants')


class TexteNormatif(Base):
    __tablename__ = 'textes_normatifs'
    id = Column(Integer, primary_key=True)
    type = Column(String(30), nullable=False)                       # RGI, note de section, note de chapitre, note explicative
    contenu = Column(Text, nullable=False)
    reference_officielle = Column(String(200), nullable=True)
    source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)
    date_debut_application = Column(Date, nullable=True)
    date_fin_application = Column(Date, nullable=True)

    source = relationship('Source', back_populates='textes')
    nomenclatures = relationship(
        'Nomenclature', secondary=textes_normatifs_nomenclature, backref='textes_normatifs'
    )


class AvisClassement(Base):
    __tablename__ = 'avis_classement'
    id = Column(Integer, primary_key=True)
    type = Column(String(20), nullable=False)                       # BTI ou décision
    numero = Column(String(50), nullable=False)                     # ex. numéro BTI officiel
    description_produit = Column(Text, nullable=False)
    code_nomenclature = Column(String(12), ForeignKey('nomenclature.code'), nullable=True)
    justification = Column(Text, nullable=True)
    date_emission = Column(Date, nullable=True)
    date_expiration = Column(Date, nullable=True)
    est_actif = Column(Boolean, default=True, nullable=False)
    en_cache = Column(Boolean, default=False, nullable=False)      # vrai si récupéré via l'API EBTI
    source_id = Column(Integer, ForeignKey('sources.id'), nullable=False)

    source = relationship('Source', back_populates='avis')

    __table_args__ = (
        UniqueConstraint('type', 'numero', name='uq_avis_type_numero'),
    )


class MesureTaric(Base):
    __tablename__ = 'mesures_taric'
    id = Column(Integer, primary_key=True)
    code_nomenclature = Column(String(12), ForeignKey('nomenclature.code'), nullable=False)
    type_mesure = Column(String(50), nullable=False)                # droit de douane, TVA, antidumping, suspension...
    taux = Column(Float, nullable=True)                             # ex. 0.08 pour 8 %
    date_debut = Column(Date, nullable=True)
    date_fin = Column(Date, nullable=True)

    __table_args__ = (
        UniqueConstraint('code_nomenclature', 'type_mesure', 'date_debut', name='uq_mesure_code_type_debut'),
    )


# Poids juridiques de référence (1 = plus contraignant) pour le seed des sources
SOURCES_DEFAUT = [
    {'nom': 'TARIC', 'poids_juridique': 1, 'url_origine': 'https://taxation-customs.ec.europa.eu/taric'},
    {'nom': 'EUR-Lex', 'poids_juridique': 1, 'url_origine': 'https://eur-lex.europa.eu'},
    {'nom': 'EBTI', 'poids_juridique': 3, 'url_origine': 'https://taxation-customs.ec.europa.eu/ebti'},
    {'nom': 'web', 'poids_juridique': 6, 'url_origine': None},
]

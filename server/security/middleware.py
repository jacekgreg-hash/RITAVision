"""Middleware combiné pour la sécurité RITA Vision.

Intègre dans un seul middleware (pour optimiser les performances) :
- Authentification (si activée)
- Rate limiting (toujours actif)
- Journalisation d'accès (si activée)

Ordre d'exécution :
1. Rate limiting (rejet rapide si limite dépassée)
2. Authentification (si activée)
3. Traitement de la requête
4. Journalisation (si activée)
"""
import os
import time
from typing import Callable

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse

from server.security.auth import AUTH_ENABLED, EXPECTED_API_KEY, get_auth_status
from server.security.rate_limit import (
    RateLimitMiddleware,
    get_rate_limit_status,
    get_remaining_requests,
    get_retry_after,
    identite as identite_quota,
    is_excluded as is_rate_limit_excluded,
    record_request,
)
from server.security.logging import AccessLogMiddleware, get_logging_status, LOG_ACCESS_ENABLED


class SecurityHeadersMiddleware:
    """Pose les en-têtes de sécurité HTTP sur chaque réponse (API purement JSON).

    Branchée en premier (la plus externe) dans server/main.py. Aucun coût,
    actif aussi en local. HSTS uniquement si la requête arrive en HTTPS
    (derrière un reverse proxy TLS)."""

    def __init__(self, app=None):
        self.app = app

    async def __call__(self, request: Request, call_next: Callable):
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = "default-src 'none'; frame-ancestors 'none'"
        response.headers['Permissions-Policy'] = 'geolocation=(), camera=(), microphone=()'
        if request.url.scheme == 'https':
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        return response


class SecurityMiddleware:
    """Middleware unifié pour auth + rate limiting + logging."""
    
    def __init__(self, app):
        self.app = app
        self.rate_limiter = RateLimitMiddleware()
        self.access_logger = AccessLogMiddleware()
    
    async def __call__(self, request: Request, call_next: Callable):
        # Étape 1 : Rate limiting (toujours vérifier en premier pour un rejet rapide)
        # Quota par clé API validée, sinon par IP (cf. rate_limit.identite).
        quota = None
        if not is_rate_limit_excluded(request.url.path):
            quota = identite_quota(request)
            ident, limite, genre = quota
            if not record_request(ident, limite, genre):
                retry_after = get_retry_after(ident)
                portee = 'clé API' if genre == 'cle' else 'IP'
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        'detail': f"Trop de requêtes. Limite : {limite} requêtes/minute par {portee}.",
                        'retry_after': retry_after,
                    },
                    headers={'Retry-After': str(retry_after), 'X-RateLimit-Scope': genre},
                )
        
        # Étape 2 : Authentification (si activée et endpoint non public)
        if AUTH_ENABLED and not self._is_public_path(request.url.path):
            api_key = request.headers.get('X-API-Key') or request.query_params.get('api_key')
            
            if not api_key:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        'detail': "Authentification requise. Fournissez une clé API valide via "
                                 "l'en-tête X-API-Key ou le paramètre api_key.",
                    },
                )
            
            if api_key != EXPECTED_API_KEY:
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={'detail': 'Clé API invalide.'},
                )
        
        # Étape 3 : Journalisation (avant le traitement pour capturer la requête)
        if LOG_ACCESS_ENABLED:
            start_time = time.time()
            request.state.log_start_time = start_time
        
        # Étape 4 : Traitement de la requête
        response = await call_next(request)

        # En-têtes de sécurité (toujours, même en local — sans coût) : l'API est
        # purement JSON, aucune ressource embarquée n'est servie.
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Content-Security-Policy'] = "default-src 'none'; frame-ancestors 'none'"
        response.headers['Permissions-Policy'] = 'geolocation=(), camera=(), microphone=()'
        if request.url.scheme == 'https':
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'

        # Étape 5 : Journalisation (après le traitement pour capturer la réponse)
        if LOG_ACCESS_ENABLED and hasattr(request.state, 'log_start_time'):
            # Le AccessLogMiddleware va logger, mais on ajoute les en-têtes de rate limiting
            if quota and quota[1] > 0:
                ident, limite, genre = quota
                response.headers['X-RateLimit-Limit'] = str(limite)
                response.headers['X-RateLimit-Remaining'] = str(get_remaining_requests(ident, limite))
                response.headers['X-RateLimit-Reset'] = str(get_retry_after(ident))
                response.headers['X-RateLimit-Scope'] = genre
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Extrait l'IP client."""
        forwarded_for = request.headers.get('X-Forwarded-For')
        if forwarded_for:
            return forwarded_for.split(',')[0].strip()
        
        real_ip = request.headers.get('X-Real-IP')
        if real_ip:
            return real_ip.strip()
        
        client = request.client
        if client:
            return client.host
        
        return 'unknown'
    
    def _is_public_path(self, path: str) -> bool:
        """Vérifie si le chemin est public (pas d'auth requise)."""
        public_paths = {'/health', '/api/v1/health', '/docs', '/openapi.json'}
        return any(path.startswith(p) for p in public_paths)


def get_security_status() -> dict:
    """Retourne le statut complet de la sécurité (pour /health)."""
    return {
        'auth': get_auth_status(),
        'rate_limit': get_rate_limit_status(),
        'logging': get_logging_status(),
    }

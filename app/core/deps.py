from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import bearer_scheme, decode_token
from app.core.settings import settings
from app.models.user import User
from app.repositories.user_repository import get_user_by_id


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = request.cookies.get("access_token") or (
        credentials.credentials if credentials else None
    )
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="인증이 필요합니다",
        )
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰이 만료되었거나 유효하지 않습니다",
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰이 만료되었거나 유효하지 않습니다",
        )
    user = await get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="인증이 필요합니다",
        )
    return user


async def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """로그인 안 해도 되는 엔드포인트에서 '로그인했으면 개인화'용으로 쓰는 옵셔널 인증.
    토큰이 없거나 유효하지 않으면 예외 없이 None 반환.

    access 토큰(30분)이 만료됐으면 refresh_token 쿠키로 사용자를 알아본다(토큰을 새로 발급하지는
    않는다). 이 경로는 401을 내지 않으므로 프런트의 '401 → /auth/refresh' 흐름이 돌지 않는다.
    예전에는 만료 즉시 비로그인으로 처리돼, AI 검색 한도 예외 계정도 IP 기준 한도(Nginx 뒤라
    모든 비로그인 요청이 같은 IP로 묶임)에 걸려 재로그인 전까지 검색이 막혔다(2026-12-03).
    """
    token = request.cookies.get("access_token") or (
        credentials.credentials if credentials else None
    )
    user_id = _subject_of(token, "access") or _refresh_cookie_subject(request)
    if not user_id:
        return None
    return await get_user_by_id(db, user_id)


def _subject_of(token: Optional[str], token_type: str) -> Optional[str]:
    if not token:
        return None
    payload = decode_token(token)  # 서명·만료·블랙리스트(로그아웃·회전) 검사 포함
    if not payload or payload.get("type") != token_type:
        return None
    return payload.get("sub") or None


def _refresh_cookie_subject(request: Request) -> Optional[str]:
    token = request.cookies.get("refresh_token")
    user_id = _subject_of(token, "refresh")
    if not user_id:
        return None
    # /auth/refresh와 같은 규칙: 데모 기간이 끝나면 게스트 refresh 토큰은 인정하지 않는다.
    if decode_token(token).get("guest") and not settings.demo_mode:
        return None
    return user_id


async def get_current_member(current_user: User = Depends(get_current_user)) -> User:
    """계정 관리 API(프로필 설정·수정, 탈퇴)용 — 게스트는 403."""
    if current_user.is_guest:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="게스트 계정에서는 사용할 수 없는 기능입니다",
        )
    return current_user


async def require_demo_mode() -> None:
    """DEMO_MODE=false면 게스트 관련 엔드포인트를 없는 것처럼 404로 응답."""
    if not settings.demo_mode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")

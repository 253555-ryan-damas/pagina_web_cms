from pathlib import Path
import uuid
from fastapi import APIRouter, HTTPException, Header, Query, Depends, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models.schemas import (
    Profile,
    ProfileUpdate,
    ProjectIn,
    ProjectUpdate,
    ProjectOut,
    MessageIn,
    MessageOut,
    MessageDetailOut,
    ArticleIn,
    ArticleUpdate,
    ArticleOut,
    CommentIn,
    CommentOut,
    LoginIn,
    TokenOut,
)
from services.portfolio_service import service
from services.auth_service import auth_service

router = APIRouter()

security = HTTPBearer(auto_error=False)
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"


def verify_admin_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    """Valida el Bearer Token firmado (HS256 con expiración) para rutas protegidas."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="No autorizado: Bearer token ausente",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = auth_service.verify_access_token(credentials.credentials)
    except PermissionError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="No autorizado: token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return str(payload.get("sub", "admin"))


@router.post("/auth/login", response_model=TokenOut, tags=["Autenticación"])
def iniciar_sesion(credentials: LoginIn):
    if not auth_service.authenticate_user(credentials.username, credentials.password):
        raise HTTPException(
            status_code=401,
            detail="Usuario o contraseña incorrectos",
        )
    return auth_service.create_access_token(credentials.username.strip())


@router.post(
    "/upload",
    tags=["Archivos"],
    dependencies=[Depends(verify_admin_token)],
)
async def subir_imagen(file: UploadFile = File(...)):
    """Guarda localmente una imagen válida en uploads/ y devuelve su URL pública."""
    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Formato no permitido. Usa jpg, jpeg, png, webp o gif.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    destination = UPLOAD_DIR / unique_name
    destination.write_bytes(content)

    return {"url": f"http://localhost:8000/uploads/{unique_name}"}


@router.get("/profile", response_model=Profile, tags=["Perfil"])
def obtener_perfil(db: Session = Depends(get_db)):
    return service.get_profile(db)


@router.put(
    "/profile",
    response_model=Profile,
    tags=["Perfil"],
    dependencies=[Depends(verify_admin_token)],
)
def actualizar_perfil(profile_data: ProfileUpdate, db: Session = Depends(get_db)):
    return service.update_profile(db, profile_data)


@router.get("/projects", response_model=List[ProjectOut], tags=["Portafolio"])
def listar_proyectos(limit: Optional[int] = Query(None), db: Session = Depends(get_db)):
    return service.get_projects(db, limit)


@router.post(
    "/projects",
    response_model=ProjectOut,
    status_code=201,
    tags=["Portafolio"],
    dependencies=[Depends(verify_admin_token)],
)
def crear_proyecto(project: ProjectIn, db: Session = Depends(get_db)):
    return service.create_project(db, project)


@router.put(
    "/projects/{project_id}",
    response_model=ProjectOut,
    tags=["Portafolio"],
    dependencies=[Depends(verify_admin_token)],
)
def actualizar_proyecto(
    project_id: str, project_data: ProjectUpdate, db: Session = Depends(get_db)
):
    updated = service.update_project(db, project_id, project_data)
    if not updated:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return updated


@router.delete(
    "/projects/{project_id}",
    status_code=204,
    tags=["Portafolio"],
    dependencies=[Depends(verify_admin_token)],
)
def eliminar_proyecto(project_id: str, db: Session = Depends(get_db)):
    if not service.delete_project(db, project_id):
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")


@router.post("/messages", response_model=MessageOut, status_code=201, tags=["Contacto"])
def enviar_mensaje(
    message: MessageIn,
    idempotency_key: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    return service.create_message(db, message)


@router.get(
    "/messages",
    response_model=List[MessageDetailOut],
    tags=["Contacto"],
    dependencies=[Depends(verify_admin_token)],
)
def listar_mensajes(db: Session = Depends(get_db)):
    return service.get_messages(db)


@router.delete(
    "/messages/{message_id}",
    status_code=204,
    tags=["Contacto"],
    dependencies=[Depends(verify_admin_token)],
)
def eliminar_mensaje(message_id: str, db: Session = Depends(get_db)):
    if not service.delete_message(db, message_id):
        raise HTTPException(status_code=404, detail="Mensaje no encontrado")


@router.get("/articles", response_model=List[ArticleOut], tags=["Blog"])
def listar_articulos(
    only_published: bool = Query(False), db: Session = Depends(get_db)
):
    return service.get_articles(db, only_published=only_published)


@router.post(
    "/articles",
    response_model=ArticleOut,
    status_code=201,
    tags=["Blog"],
    dependencies=[Depends(verify_admin_token)],
)
def crear_articulo(
    article: ArticleIn,
    idempotency_key: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    try:
        return service.create_article(db, article)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put(
    "/articles/{article_id}",
    response_model=ArticleOut,
    tags=["Blog"],
    dependencies=[Depends(verify_admin_token)],
)
def actualizar_articulo(
    article_id: str, article_data: ArticleUpdate, db: Session = Depends(get_db)
):
    try:
        updated = service.update_article(db, article_id, article_data)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))
    if not updated:
        raise HTTPException(status_code=404, detail="Artículo no encontrado")
    return updated


@router.delete(
    "/articles/{article_id}",
    status_code=204,
    tags=["Blog"],
    dependencies=[Depends(verify_admin_token)],
)
def eliminar_articulo(article_id: str, db: Session = Depends(get_db)):
    if not service.delete_article(db, article_id):
        raise HTTPException(status_code=404, detail="Artículo no encontrado")


@router.get(
    "/articles/{article_id}/comments",
    response_model=List[CommentOut],
    tags=["Comentarios"],
)
def listar_comentarios_articulo(article_id: str, db: Session = Depends(get_db)):
    comments = service.get_article_comments(db, article_id)
    if comments is None:
        raise HTTPException(status_code=404, detail="Artículo no encontrado")
    return comments


@router.post(
    "/articles/{article_id}/comments",
    response_model=CommentOut,
    status_code=201,
    tags=["Comentarios"],
)
def crear_comentario_articulo(
    article_id: str, comment: CommentIn, db: Session = Depends(get_db)
):
    created = service.create_comment(db, article_id, comment)
    if created is None:
        raise HTTPException(status_code=404, detail="Artículo no encontrado")
    return created


@router.get(
    "/comments",
    response_model=List[CommentOut],
    tags=["Comentarios"],
    dependencies=[Depends(verify_admin_token)],
)
def listar_todos_comentarios(db: Session = Depends(get_db)):
    return service.get_all_comments(db)


@router.delete(
    "/comments/{comment_id}",
    status_code=204,
    tags=["Comentarios"],
    dependencies=[Depends(verify_admin_token)],
)
def eliminar_comentario(comment_id: str, db: Session = Depends(get_db)):
    if not service.delete_comment(db, comment_id):
        raise HTTPException(status_code=404, detail="Comentario no encontrado")

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from models.db_models import (
    ProfileDB,
    ProjectDB,
    MessageDB,
    ArticleDB,
    CommentDB,
)
from models.schemas import (
    ProjectIn,
    ProjectUpdate,
    MessageIn,
    ArticleIn,
    ArticleUpdate,
    ProfileUpdate,
    CommentIn,
)
from typing import List, Optional


class PortfolioService:
    def get_profile(self, db: Session) -> ProfileDB:
        profile = db.query(ProfileDB).first()
        # Si es la primera vez que arranca y no hay perfil, crea uno inicial
        if not profile:
            profile = ProfileDB(
                full_name="Brandon Ryan Damas López",
                value_proposition="Desarrollador de Software & Estudiante de Ingeniería en TI",
                bio="Construyendo aplicaciones web escalables y soluciones móviles con arquitecturas limpias.",
                avatar_url=None,
                skills=["Python", "FastAPI", "React", "SQLite"],
                certificates=[],
                social_links={"github": "https://github.com/tuusuario"},
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
        return profile

    def update_profile(self, db: Session, data: ProfileUpdate) -> ProfileDB:
        profile = self.get_profile(db)
        profile.full_name = data.full_name
        profile.value_proposition = data.value_proposition
        profile.bio = data.bio
        profile.social_links = data.social_links
        if data.avatar_url is not None:
            profile.avatar_url = data.avatar_url or None
        if data.skills is not None:
            profile.skills = [s.strip() for s in data.skills if s.strip()]
        if data.certificates is not None:
            profile.certificates = [cert.model_dump() for cert in data.certificates]
        profile.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(profile)
        return profile

    def get_projects(self, db: Session, limit: Optional[int] = None) -> List[ProjectDB]:
        query = db.query(ProjectDB).order_by(ProjectDB.created_at.desc())
        if limit:
            return query.limit(limit).all()
        return query.all()

    def create_project(self, db: Session, proj_data: ProjectIn) -> ProjectDB:
        new_proj = ProjectDB(**proj_data.model_dump())
        db.add(new_proj)
        db.commit()
        db.refresh(new_proj)
        return new_proj

    def update_project(
        self, db: Session, project_id: str, proj_data: ProjectUpdate
    ) -> Optional[ProjectDB]:
        proj = db.query(ProjectDB).filter(ProjectDB.project_id == project_id).first()
        if not proj:
            return None

        update_fields = proj_data.model_dump(exclude_unset=True)
        for key, value in update_fields.items():
            setattr(proj, key, value)

        db.commit()
        db.refresh(proj)
        return proj

    def delete_project(self, db: Session, project_id: str) -> bool:
        proj = db.query(ProjectDB).filter(ProjectDB.project_id == project_id).first()
        if not proj:
            return False
        db.delete(proj)
        db.commit()
        return True

    def create_message(self, db: Session, msg_data: MessageIn) -> MessageDB:
        new_msg = MessageDB(**msg_data.model_dump(), status="NO_LEIDO")
        db.add(new_msg)
        db.commit()
        db.refresh(new_msg)
        return new_msg

    def get_messages(self, db: Session) -> List[MessageDB]:
        return db.query(MessageDB).order_by(MessageDB.received_at.desc()).all()

    def delete_message(self, db: Session, message_id: str) -> bool:
        msg = db.query(MessageDB).filter(MessageDB.message_id == message_id).first()
        if not msg:
            return False
        db.delete(msg)
        db.commit()
        return True

    def get_articles(
        self, db: Session, only_published: bool = False
    ) -> List[ArticleDB]:
        query = db.query(ArticleDB)
        if only_published:
            query = query.filter(ArticleDB.status == "PUBLICADO")
        return query.order_by(ArticleDB.created_at.desc()).all()

    def create_article(self, db: Session, art_data: ArticleIn) -> ArticleDB:
        # Validar Invariante: Slug único en la base de datos
        existing = db.query(ArticleDB).filter(ArticleDB.slug == art_data.slug).first()
        if existing:
            raise ValueError(f"El slug '{art_data.slug}' ya existe.")

        published_at = (
            datetime.now(timezone.utc) if art_data.status == "PUBLICADO" else None
        )
        new_art = ArticleDB(**art_data.model_dump(), published_at=published_at)
        db.add(new_art)
        db.commit()
        db.refresh(new_art)
        return new_art

    def update_article(
        self, db: Session, article_id: str, art_data: ArticleUpdate
    ) -> Optional[ArticleDB]:
        art = db.query(ArticleDB).filter(ArticleDB.article_id == article_id).first()
        if not art:
            return None

        update_fields = art_data.model_dump(exclude_unset=True)

        if "slug" in update_fields and update_fields["slug"] != art.slug:
            existing = (
                db.query(ArticleDB)
                .filter(
                    ArticleDB.slug == update_fields["slug"],
                    ArticleDB.article_id != article_id,
                )
                .first()
            )
            if existing:
                raise ValueError(f"El slug '{update_fields['slug']}' ya existe.")

        for key, value in update_fields.items():
            setattr(art, key, value)

        if "status" in update_fields:
            if update_fields["status"] == "PUBLICADO" and art.published_at is None:
                art.published_at = datetime.now(timezone.utc)
            elif update_fields["status"] == "BORRADOR":
                art.published_at = None

        db.commit()
        db.refresh(art)
        return art

    def delete_article(self, db: Session, article_id: str) -> bool:
        art = db.query(ArticleDB).filter(ArticleDB.article_id == article_id).first()
        if not art:
            return False
        db.delete(art)
        db.commit()
        return True

    def get_article_comments(
        self, db: Session, article_id: str
    ) -> Optional[List[CommentDB]]:
        art = db.query(ArticleDB).filter(ArticleDB.article_id == article_id).first()
        if not art:
            return None
        return (
            db.query(CommentDB)
            .filter(CommentDB.article_id == article_id)
            .order_by(CommentDB.created_at.desc())
            .all()
        )

    def create_comment(
        self, db: Session, article_id: str, comment_data: CommentIn
    ) -> Optional[CommentDB]:
        art = db.query(ArticleDB).filter(ArticleDB.article_id == article_id).first()
        if not art:
            return None
        new_comment = CommentDB(
            article_id=article_id,
            author_name=comment_data.author_name.strip(),
            content=comment_data.content.strip(),
        )
        db.add(new_comment)
        db.commit()
        db.refresh(new_comment)
        return new_comment

    def get_all_comments(self, db: Session) -> List[CommentDB]:
        return db.query(CommentDB).order_by(CommentDB.created_at.desc()).all()

    def delete_comment(self, db: Session, comment_id: str) -> bool:
        comment = (
            db.query(CommentDB).filter(CommentDB.comment_id == comment_id).first()
        )
        if not comment:
            return False
        db.delete(comment)
        db.commit()
        return True


service = PortfolioService()

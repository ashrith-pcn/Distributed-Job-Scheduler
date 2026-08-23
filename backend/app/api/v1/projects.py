from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.models.schema import Project, Organization, OrganizationMember, User, UserRole
from app.schemas.schemas import ProjectCreate, ProjectResponse
from app.core.rbac import get_current_user, require_role

router = APIRouter(prefix="/projects", tags=["Projects"])

@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    proj_in: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.MEMBER]))
):
    # Find user's organization
    membership = db.query(OrganizationMember).filter(OrganizationMember.user_id == current_user.id).first()
    if not membership:
        # Create default organization if none exists
        org = Organization(name="Default Organization")
        db.add(org)
        db.commit()
        db.refresh(org)
        org_id = org.id
        db.add(OrganizationMember(user_id=current_user.id, organization_id=org_id, role=current_user.role))
        db.commit()
    else:
        org_id = membership.organization_id

    project = Project(
        organization_id=org_id,
        name=proj_in.name,
        description=proj_in.description
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get("", response_model=List[ProjectResponse])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Project).order_by(Project.created_at.desc()).all()

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project

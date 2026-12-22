from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.identity.dependencies import get_current_user
from app.modules.identity.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMembership, WorkspaceRole
from app.modules.workspaces.service import get_active_membership


class WorkspaceContext:
    """Authenticated user's resolved tenant workspace and membership."""

    def __init__(
        self,
        *,
        workspace: Workspace,
        membership: WorkspaceMembership,
        user: User,
    ) -> None:
        self.workspace = workspace
        self.membership = membership
        self.user = user


def get_workspace_context(
    workspace_id: Annotated[str, Path(min_length=1, max_length=36)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceContext:
    """Resolve and authorize membership for the requested workspace."""
    resolved = get_active_membership(
        db,
        workspace_id=workspace_id,
        user_id=current_user.id,
    )
    if resolved is None:
        # Return 404 to avoid leaking whether a foreign workspace ID exists.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )
    workspace, membership = resolved
    return WorkspaceContext(
        workspace=workspace,
        membership=membership,
        user=current_user,
    )


def require_workspace_roles(
    *allowed_roles: WorkspaceRole,
) -> Callable[[WorkspaceContext], WorkspaceContext]:
    """Enforce workspace role membership on a route dependency."""
    allowed_values = {role.value for role in allowed_roles}

    def _guard(
        ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    ) -> WorkspaceContext:
        if ctx.membership.role not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient workspace permissions for this operation.",
            )
        return ctx

    return _guard

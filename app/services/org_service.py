from ..models import Organization, OrganizationMember, OrganizationMemberRole, User
from ..utils import ORG_ANY_ROLES, ORG_ADMIN_ROLES, ORG_OWNER_ROLES
from ..utils import normalize_payloads, check_org_membership
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import ActivityType, ModelType
from sqlalchemy import select, not_
from fastapi import HTTPException
from ..utils import log_activity
from uuid import UUID
from ..schemas import (
    OrganizationCreate,
    OrganizationMemberCreate,
    OrganizationUpdate,
)


class OrgService:
    """
        service class for organization routes operations
    """

    async def get_user_orgs(self, current_user: UUID, db: AsyncSession):
        result = await db.execute(
            select(Organization)
            .join(OrganizationMember, OrganizationMember.org_id == Organization.id)
            .where(OrganizationMember.user_id == current_user)
        )
        return result.scalars().all()

    
    async def create_org(
            self, 
            current_user: UUID,  
            data: OrganizationCreate, 
            db: AsyncSession
    ):
        result = await db.execute(
            select(Organization).where(Organization.slug == data.slug)
        )
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(status_code=409, detail="Organization already exists")

        data_dict = data.model_dump()
        data_dict["owner_id"] = current_user
        data_dict = normalize_payloads(data_dict)
        org = Organization(**data_dict)

        db.add(org)
        await db.flush()

        # adds owner to the member
        owner = OrganizationMember(
            org_id = org.id,
            user_id =  current_user,
            role = OrganizationMemberRole.OWNER
        )
        db.add(owner)
        await db.flush()

        # records activty
        await log_activity(
            current_user,
            ActivityType.CREATED,
            ModelType.ORGANIZATIONS,
            org.id,
            org.id,
            db,
            model_name=org.name,
        )
        await log_activity(
            current_user,
            ActivityType.CREATED,
            ModelType.ORGANIZATION_MEMBERS,
            owner.id,
            org.id,
            db,
        )
        await db.commit()
        await db.refresh(org)

        return org

    async def get_org(
            self, 
            org_id: UUID, 
            current_user: UUID, 
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ANY_ROLES, db)

        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()

        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")

        return org


    async def update_org(
            self, 
            org_id: UUID, 
            current_user: UUID, 
            data: OrganizationUpdate, 
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ADMIN_ROLES, db)

        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()

        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")

        updated_data = normalize_payloads(data.model_dump(exclude_unset=True))
        for field, value in updated_data.items():
            setattr(org, field, value)

        await log_activity(
            current_user,
            ActivityType.UPDATED,
            ModelType.ORGANIZATIONS,
            org.id,
            org_id,
            db,
            model_name=org.name,
        )
        await db.commit()
        await db.refresh(org)
        return org


    async def delete_org(
            self, 
            org_id: UUID, 
            current_user: UUID, 
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_OWNER_ROLES, db)

        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()

        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")

        await log_activity(
            current_user,
            ActivityType.DELETED,
            ModelType.ORGANIZATIONS,
            org.id,
            org_id,
            db,
            model_name=org.name,
        )
        await db.delete(org)
        await db.commit()
        return {"message": "Organization deleted successfully"}


    async def add_member(
            self, 
            org_id: UUID,
            current_user: UUID,
            data: OrganizationMemberCreate, 
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ADMIN_ROLES, db)
        
        org_result = await db.execute(
            select(Organization).where(Organization.id == org_id)
        )
        org = org_result.scalar_one_or_none()

        if not org:
                raise HTTPException(status_code=404, detail="Organization not found")

        # Check if member already exists
        member_result = await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.org_id == org_id,
                OrganizationMember.user_id == data.user_id,
            )
        )
        existing_member = member_result.scalar_one_or_none()

        if existing_member:
            raise HTTPException(
                status_code=409, detail="Member already exists in organization"
            )

        # Create new member
        user_result = await db.execute(
            select(User).where(User.id == data.user_id)
        )

        user = user_result.scalar_one_or_none()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found"
            )

        member = OrganizationMember(
            **normalize_payloads(data.model_dump()),
            org_id=org_id
        )
       
        db.add(member)
        await db.flush()
        await log_activity(
            current_user,
            ActivityType.CREATED,
            ModelType.ORGANIZATION_MEMBERS,
            member.id,
            org_id,
            db,
        )
        await db.commit()
        await db.refresh(member)
        return member


    async def get_members(
            self, 
            org_id: UUID,
            current_user: UUID,    
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ANY_ROLES, db)

        result = await db.execute(
            select(OrganizationMember).where(OrganizationMember.org_id == org_id)
        )
        members = result.scalars().all()

        if not members:
            return []

        return members


    async def get_member(
            self, 
            org_id: UUID, 
            member_id: UUID, 
            current_user: UUID,
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ANY_ROLES, db)

        result = await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.org_id == org_id, OrganizationMember.id == member_id
            )
        )
        member = result.scalar_one_or_none()

        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        return member


    async def remove_member(
            self, 
            org_id: UUID, 
            member_id: UUID,
            current_user: UUID,
            db: AsyncSession
    ):
        await check_org_membership(org_id, current_user, ORG_ADMIN_ROLES, db)

        result = await db.execute(
            select(OrganizationMember).where(
                OrganizationMember.org_id == org_id, OrganizationMember.id == member_id
            )
        )
        member = result.scalar_one_or_none()

        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        await log_activity(
            current_user,
            ActivityType.DELETED,
            ModelType.ORGANIZATION_MEMBERS,
            member.id,
            org_id,
            db,
        )
        await db.delete(member)
        await db.commit()
        return {"message": "Member removed successfully"}

    async def get_member_candidates(self, org_id: UUID, current_user, db: AsyncSession):
        """
            Get users that are not already members of this organization.
        """
        await check_org_membership(org_id, current_user, ORG_ADMIN_ROLES, db)
        existing_members = select(
            OrganizationMember.user_id
        ).where(
            OrganizationMember.org_id == org_id
        )

        result = await db.execute(
            select(User.id, User.full_name)
            .where(User.id.not_in(existing_members))
        )

        return result.all()

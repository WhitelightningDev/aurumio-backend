from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserPublic, UserUpdate


router = APIRouter()


@router.get("/me", response_model=UserPublic)
async def me(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await UserRepository(db).get_by_id(current["id"])  # type: ignore[index]
    return user


@router.patch("/me", response_model=UserPublic)
async def update_me(payload: UserUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = UserRepository(db)
    user: User | None = await repo.get_by_id(current["id"])  # type: ignore[index]
    assert user
    if payload.account_name is not None:
        user.account_name = payload.account_name
    if payload.cell_number is not None:
        user.cell_number = payload.cell_number
    if payload.notify_whatsapp is not None:
        user.notify_whatsapp = payload.notify_whatsapp
    if payload.notify_sms is not None:
        user.notify_sms = payload.notify_sms
    if payload.notify_email is not None:
        user.notify_email = payload.notify_email
    await db.commit()
    return user


# New spec-conformant endpoints
@router.get("/me/profile", response_model=UserPublic)
async def get_profile(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await UserRepository(db).get_by_id(current["id"])  # type: ignore[index]
    return user


@router.patch("/me/profile", response_model=UserPublic)
async def patch_profile(payload: UserUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await update_me(payload, current, db)


from app.schemas.address import AddressCreate, AddressUpdate, AddressPublic
from app.repositories.address import AddressRepository
from app.models.address import UserAddress
from uuid import uuid4


@router.get("/me/addresses", response_model=list[AddressPublic])
async def list_addresses(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await AddressRepository(db).list_for_user(current["id"])  # type: ignore[index]


@router.post("/me/addresses", response_model=AddressPublic)
async def add_address(payload: AddressCreate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    addr = UserAddress(
        id=str(uuid4()),
        user_id=current["id"],  # type: ignore[index]
        label=payload.label,
        street=payload.street,
        city=payload.city,
        province=payload.province,
        postal_code=payload.postal_code,
        pudo_locker_code=payload.pudo_locker_code,
        is_default=payload.is_default,
    )
    repo = AddressRepository(db)
    await repo.add(addr)
    await db.commit()
    return addr


@router.patch("/me/addresses/{address_id}", response_model=AddressPublic)
async def patch_address(address_id: str, payload: AddressUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = AddressRepository(db)
    addr = await repo.get(address_id)
    if not addr or addr.user_id != current["id"]:  # type: ignore[index]
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "Address"})
    for field in ["label", "street", "city", "province", "postal_code", "pudo_locker_code", "is_default"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(addr, field, val)
    await db.commit()
    return addr


@router.delete("/me/addresses/{address_id}")
async def delete_address(address_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = AddressRepository(db)
    addr = await repo.get(address_id)
    if not addr or addr.user_id != current["id"]:  # type: ignore[index]
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "Address"})
    await db.delete(addr)
    await db.commit()
    return {"ok": True}


from app.schemas.banking import BankDetailCreate, BankDetailUpdate, BankDetailPublic
from app.repositories.banking import UserBankRepository
from app.models.banking import UserBankDetail


@router.get("/me/bank", response_model=BankDetailPublic | None)
async def get_bank(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await UserBankRepository(db).get_for_user(current["id"])  # type: ignore[index]


@router.post("/me/bank", response_model=BankDetailPublic)
async def set_bank(payload: BankDetailCreate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = UserBankRepository(db)
    existing = await repo.get_for_user(current["id"])  # type: ignore[index]
    if existing:
        # overwrite
        for field, val in payload.dict().items():
            setattr(existing, field, val)
        await db.commit()
        return existing
    obj = UserBankDetail(id=str(uuid4()), user_id=current["id"], **payload.dict())  # type: ignore[index]
    await repo.add(obj)
    await db.commit()
    return obj


@router.patch("/me/bank", response_model=BankDetailPublic)
async def patch_bank(payload: BankDetailUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = UserBankRepository(db)
    obj = await repo.get_for_user(current["id"])  # type: ignore[index]
    if not obj:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "Bank details"})
    for k, v in payload.dict(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    return obj


@router.get("/me/notifications")
async def get_notifications(current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await UserRepository(db).get_by_id(current["id"])  # type: ignore[index]
    return {
        "notify_whatsapp": user.notify_whatsapp,
        "notify_sms": user.notify_sms,
        "notify_email": user.notify_email,
    }


@router.patch("/me/notifications")
async def patch_notifications(payload: UserUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await UserRepository(db).get_by_id(current["id"])  # type: ignore[index]
    if payload.notify_whatsapp is not None:
        user.notify_whatsapp = payload.notify_whatsapp
    if payload.notify_sms is not None:
        user.notify_sms = payload.notify_sms
    if payload.notify_email is not None:
        user.notify_email = payload.notify_email
    await db.commit()
    return {"ok": True}

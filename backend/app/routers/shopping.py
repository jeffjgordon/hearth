from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models.shopping import ShoppingItem, ShoppingList
from app.models.user import User
from app.schemas.shopping import ItemCreate, ItemResponse, ItemUpdate, ListCreate, ListResponse

router = APIRouter(prefix="/shopping", tags=["shopping"])


def _get_or_404(db: Session, model, obj_id: int, label: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} {obj_id} not found.")
    return obj


@router.get("/lists", response_model=List[ListResponse])
def get_lists(db: Session = Depends(get_db)):
    """Every list with its items, so the tab loads in one request."""
    return db.query(ShoppingList).options(selectinload(ShoppingList.items)).order_by(ShoppingList.id).all()


@router.post("/lists", response_model=ListResponse, status_code=status.HTTP_201_CREATED)
def create_list(body: ListCreate, db: Session = Depends(get_db)):
    shopping_list = ShoppingList(name=body.name)
    db.add(shopping_list)
    db.commit()
    db.refresh(shopping_list)
    return shopping_list


@router.put("/lists/{list_id}", response_model=ListResponse)
def rename_list(list_id: int, body: ListCreate, db: Session = Depends(get_db)):
    shopping_list = _get_or_404(db, ShoppingList, list_id, "List")
    shopping_list.name = body.name
    db.commit()
    db.refresh(shopping_list)
    return shopping_list


@router.delete("/lists/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_list(list_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, ShoppingList, list_id, "List"))
    db.commit()


@router.post("/lists/{list_id}/items", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def add_item(list_id: int, body: ItemCreate, db: Session = Depends(get_db)):
    _get_or_404(db, ShoppingList, list_id, "List")
    if body.added_by_user_id is not None:
        _get_or_404(db, User, body.added_by_user_id, "User")
    item = ShoppingItem(list_id=list_id, **body.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("/lists/{list_id}/clear-checked", status_code=status.HTTP_204_NO_CONTENT)
def clear_checked(list_id: int, db: Session = Depends(get_db)):
    _get_or_404(db, ShoppingList, list_id, "List")
    db.query(ShoppingItem).filter(ShoppingItem.list_id == list_id, ShoppingItem.is_checked.is_(True)).delete()
    db.commit()


@router.patch("/items/{item_id}", response_model=ItemResponse)
def update_item(item_id: int, body: ItemUpdate, db: Session = Depends(get_db)):
    item = _get_or_404(db, ShoppingItem, item_id, "Item")
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:  # a null name or checked state would break the NOT NULL columns
            setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, ShoppingItem, item_id, "Item"))
    db.commit()

from app.auth.routes import hash_password
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Account, Category, User


DEFAULT_CATEGORIES = [
    ("Income", "income", False),
    ("Housing", "expense", True),
    ("Utilities", "expense", True),
    ("Groceries", "expense", True),
    ("Dining", "expense", True),
    ("Transportation", "expense", True),
    ("Medical", "expense", True),
    ("Insurance", "expense", True),
    ("Debt", "expense", True),
    ("Savings", "expense", True),
    ("Pets", "expense", True),
    ("Subscriptions", "expense", True),
    ("Household", "expense", True),
    ("Miscellaneous", "expense", True),
    ("Transfer", "transfer", False),
    ("Uncategorized", "expense", False),
]


def get_or_create_user(db, name, password, is_admin=False):
    user = db.query(User).filter(User.name == name).first()
    if user:
        return user

    if not password:
        raise RuntimeError(f"Missing initial password for {name}")

    user = User(
        name=name,
        password_hash=hash_password(password),
        is_admin=is_admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_or_create_category(db, name, category_type, is_editable, sort_order):
    category = db.query(Category).filter(Category.name == name).first()
    if category:
        changed = False
        if category.category_type != category_type:
            category.category_type = category_type
            changed = True
        if category.is_editable != is_editable:
            category.is_editable = is_editable
            changed = True
        if category.sort_order != sort_order:
            category.sort_order = sort_order
            changed = True
        if changed:
            db.commit()
            db.refresh(category)
        return category

    category = Category(
        name=name,
        category_type=category_type,
        is_editable=is_editable,
        sort_order=sort_order,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def get_or_create_account(db, user_id, name, account_type="checking"):
    account = (
        db.query(Account)
        .filter(Account.user_id == user_id, Account.name == name)
        .first()
    )
    if account:
        return account

    account = Account(
        user_id=user_id,
        name=name,
        account_type=account_type,
        balance_cents=0,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def main():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        chris = get_or_create_user(
            db,
            "Chris",
            settings.initial_chris_password,
            is_admin=True,
        )
        jif = get_or_create_user(
            db,
            "Jif",
            settings.initial_jif_password,
            is_admin=False,
        )

        seeded_categories: dict[str, Category] = {}
        for i, (name, ctype, editable) in enumerate(DEFAULT_CATEGORIES):
            seeded_categories[name] = get_or_create_category(db, name, ctype, editable, i)

        chris_account = get_or_create_account(db, chris.id, "Chris Checking")
        jif_account = get_or_create_account(db, jif.id, "Jif Checking")

        print("Seed complete")
        print(f"CHRIS_USER_ID={chris.id}")
        print(f"JIF_USER_ID={jif.id}")
        print(f"CHRIS_ACCOUNT_ID={chris_account.id}")
        print(f"JIF_ACCOUNT_ID={jif_account.id}")
        print(f"CATEGORIES_SEEDED={len(seeded_categories)}")
        for name, cat in seeded_categories.items():
            print(f"  CATEGORY_{name.upper()}_ID={cat.id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

from app.auth.routes import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Account, Category, User
from app.config import settings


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


def get_or_create_category(db, name, category_type):
    category = db.query(Category).filter(Category.name == name).first()
    if category:
        return category

    category = Category(name=name, category_type=category_type)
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

        uncategorized = get_or_create_category(db, "Uncategorized", "expense")
        income = get_or_create_category(db, "Income", "income")
        household = get_or_create_category(db, "Household", "expense")

        chris_account = get_or_create_account(db, chris.id, "Chris Checking")
        jif_account = get_or_create_account(db, jif.id, "Jif Checking")

        print("Seed complete")
        print(f"CHRIS_USER_ID={chris.id}")
        print(f"JIF_USER_ID={jif.id}")
        print(f"CHRIS_ACCOUNT_ID={chris_account.id}")
        print(f"JIF_ACCOUNT_ID={jif_account.id}")
        print(f"UNCATEGORIZED_CATEGORY_ID={uncategorized.id}")
        print(f"INCOME_CATEGORY_ID={income.id}")
        print(f"HOUSEHOLD_CATEGORY_ID={household.id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

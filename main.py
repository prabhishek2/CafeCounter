"""Role-based entry point for the billing project."""

from auth import authenticate_admin


def main():
    role = input("Choose role (customer/admin): ").strip().lower()

    if role == "customer":
        import customer

        customer.run_customer()
    elif role == "admin":
        if not authenticate_admin():
            return

        # These admin-only modules are imported only after password approval.
        import table
        import admin

        table.initialize_tables()
        admin.run_admin_menu()
    else:
        print("Please choose customer or admin.")


if __name__ == "__main__":
    main()

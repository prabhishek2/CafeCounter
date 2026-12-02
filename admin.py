# menu={'chai':15,
#       'coffe':20,
#       'water':15}

# def add_Item(item:str,price:int):
#     menu[item]=price
#     return menu

# add=add_Item('cold_drinks',40)
# print(add)

# def update_price():
#     item=input('enter thke item name :')
#     price=int(input('enter the amount '))
#     menu[item]=price
#     return menu

# update=update_price()
# print(update)

from auth import authenticate_admin
from database import connection

def add_item():
    conn=connection()
    cursor=conn.cursor()
    try:
        querry="insert into menu(item_name,price)values(%s,%s)"
        item=input('enter the item name :')
        rate=int(input('enter the rate :'))
        cursor.execute(querry,(item,rate))
        conn.commit()
        print('Item is added to menu')
    
    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

def update_price():
    conn=connection()
    cursor=conn.cursor()
    
    try:
        querry='update menu set price=%s where item_name=%s'
        new_rate=int(input('enter the rate :'))
        item=input('enter the item name whose rate u wnat to update :')
        cursor.execute(querry,(new_rate,item))
        conn.commit()
        print('Price has been updated')

    except Exception:
        conn.rollback()
        raise
    
    finally:
        cursor.close()
        conn.close()


def delete_item():
    conn=connection()
    cursor=conn.cursor()
    try:
        querry="delete from menu where item_name=%s"
        item=input('enter the item name')
        cursor.execute(querry,(item,))
        conn.commit()
        print('Itme has been removed form menu ')

    except Exception:
        conn.rollback()
        raise
        
    finally:
        cursor.close()
        conn.close()

def run_admin_menu():
    while True:
        print("\n1. Add item")
        print("2. Update price")
        print("3. Delete item")
        print("0. Exit")

        try:
            choice = int(input("Choose an operation: "))
        except ValueError:
            print("Please enter a number.")
            continue

        if choice == 1:
            add_item()
        elif choice == 2:
            update_price()
        elif choice == 3:
            delete_item()
        elif choice == 0:
            break
        else:
            print("Choose 0, 1, 2, or 3.")

if __name__ == "__main__":
    if authenticate_admin():
        run_admin_menu()

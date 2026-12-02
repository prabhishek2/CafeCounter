from database import connection
cart={}
def menu():
    conn=connection()
    cursor=conn.cursor()
    try:
        querry='select item_name, price from menu'
        cursor.execute(querry)
        data=cursor.fetchall()
        menu_item={}
        for item_name,price in data:
            menu_item[item_name]=price
        conn.commit()
        return menu_item
    finally:
        cursor.close()
        conn.close()

def customer_record(phone,points):
    conn=connection()
    cursor=conn.cursor()
    try:
        querry='''insert into customers(phone,points)values(%s,%s)
        on conflict (phone)
        do update set points = customers.points + excluded.points'''
        cursor.execute(querry,(phone,points))
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

menu_item={}

def item():
    product=input('enter the item u want to purcahse :')
    
    if product in menu_item:
        quantity=int(input('enter the amount u want :'))
        cart[product]=quantity
    else:
        print('sorry,product is unavilable pls choose another one')

def show():
    print( cart)

def delete():
    product=input('entr the item u want to delete :')
    if product in cart:
        cart.pop(product)
        print('item has deleted')
    else:
        print('item u enter is not present in the caart')

def bill():
    bill=0
    gst=12
    for it,quantity in cart.items():
        bill=bill+quantity*menu_item[it]
    total_bill=bill+(bill*gst/100)
    return total_bill

    

def run_customer():
    global menu_item
    num=(input('pls enter ur mobile number :'))
    print('welcome ')
    menu_item=menu()
    print(menu_item)
    
    operate={'add':1,'show':2,'delete':3,'bill':4,'exit':0}
    for it,quantity in operate.items(): 
        print(f'{it}  {quantity}' )
    while True:

        choose=int(input('enter the number according to operation : '))
        if choose==1:
            item()
        elif choose==2:
            show()
        elif choose==3:
            delete()
        elif choose==4:
            total=bill()
            print('total amount :',total)
            points_earned=int(total // 100)
            print('points earned :',points_earned)
            customer_record(num, points_earned)
            break


        elif choose==0:
            break
        else:
            print('choose between 0,1,2,3,4')


if __name__ == "__main__":
    run_customer()

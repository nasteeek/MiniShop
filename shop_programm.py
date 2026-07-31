import sqlite3

class IncorrectInput(Exception): pass

class DataBase:
    def __init__(self):
        self.database = sqlite3.connect('shop_info.db')
        self.cursor = self.database.cursor()
        self.create_tables()
        self.add_default_products()

    def commit(self):
        self.database.commit()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name VARCHAR(40) UNIQUE,
            user_password VARCHAR(40),
            balance INTEGER
                )
            ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name VARCHAR(100),
            product_price INTEGER,
            product_amount INTEGER
                )
            ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            count_product INTEGER,
            date_order DATETIME,
            FOREIGN KEY(user_id) REFERENCES users(user_id),
            FOREIGN KEY(product_id) REFERENCES products(product_id)
                )
            ''')

        self.commit()

    def add_default_products(self):
        self.cursor.execute('SELECT COUNT(*) FROM products')

        if self.cursor.fetchone()[0] > 0:
            return

        products = [
            ('Кофе', 300, 20),
            ('Чай', 150, 30),
            ('Шоколад', 100, 50)
            ]

        self.cursor.executemany(
            'INSERT INTO products(product_name, product_price, product_amount) VALUES (?, ?, ?)',
                products
                )

        self.commit()

class Authorization:
    def __init__(self, db):
        self.db = db
        self.cursor = db.cursor
        self.user_name = None
        self.user_password = None
        self.balance = 0

    def login(self):
        while True:
            self.user_name = input('Введите имя пользователя:')
            self.user_password = input('Введите пароль:')
            self.cursor.execute('SELECT user_password FROM users WHERE user_name=?', (self.user_name,)) #добавить проверку на пароль
            user = self.cursor.fetchone()
            if user is None:
                print('Пользователь с данным именем не найден!')
            elif user[0] != self.user_password:
                print('Введен неверный пароль!')
            else:
                print('Вы успешно вошли!')
                return self.user_name


    def registr(self):
        self.user_name = input('Введите имя пользователя:')
        self.user_password = self.protect_password()
        user_password2 = input('Введите пароль еще раз:')
        if self.user_password == user_password2:
            print('Аккаунт успешно создан!')
        else:
            while self.user_password != user_password2:
                print('Пароли не совпадают!\nВведите пароль еще раз:')
                user_password2 = self.protect_password()
        self.cursor.execute('INSERT INTO users(user_name, user_password, balance) VALUES (?, ?, ?)', (self.user_name, self.user_password, self.balance,))
        self.db.commit()
        return self.user_name

    def protect_password(self):
        user_password = input('Введите пароль:')
        while len(user_password) < 8:
            user_password = input('Пароль должен состоять как минимум из 8 символов!')
        return user_password

class PersonalAccount:
    def __init__(self, db, user_name):
        self.db = db
        self.cursor = self.db.cursor
        self.user_name = user_name
        self.cursor.execute('SELECT balance FROM users WHERE user_name=?', (self.user_name,))
        self.balance = self.cursor.fetchone()[0]

    def get_balance(self):
        print(f'Ваш баланс: {self.balance}')
        return self.balance

    def add_balance(self):
        self.cursor.execute('SELECT balance FROM users WHERE user_name=?', (self.user_name,))
        self.balance = self.cursor.fetchone()[0]
        try:
            value = abs(int(input('Введите сумму на которую хотите пополнить баланс:')))
            self.balance = self.balance + value
            self.cursor.execute('UPDATE users SET balance= ? WHERE user_name=?', (self.balance, self.user_name,))
            self.db.commit()
            print(f'Ваш баланс пополнен на {value}. Общая сумма: {self.balance}')
            return self.balance
        except ValueError:
            print('Неккоректное число!')

    def my_orders(self):
        self.cursor.execute('SELECT product_name, count_product * product_price, date_order FROM orders ' \
                                            '   JOIN users ON orders.user_id = users.user_id ' \
                                            '   JOIN products ON orders.product_id = products.product_id ' \
                                            'WHERE user_name=? ' \
                                            'GROUP BY order_id', (self.user_name,))
        my_orders = self.cursor.fetchall()
        for my_order in my_orders:
            print(my_order)

class Catalog:
    def __init__(self, db):
        self.db = db
        self.cursor = db.cursor

    def show(self):
        self.cursor.execute('SELECT product_name, product_price FROM products')
        catalog_list = self.cursor.fetchall()
        for el in catalog_list:
            print(el)
            while True:
                a = input('Типо кнопка нажимаю 1-купить или 2-пролистать, 3 - к корзине, 4 - выход в меню')
                if a == '1':
                    count_prod = abs(int(input('Введите количество:')))

                    self.cursor.execute('SELECT product_amount FROM products WHERE product_name=?', (el[0],))  #находим сколько всего продукта на складе
                    pr_cnt = self.cursor.fetchone()[0]

                    if count_prod <= pr_cnt:
                        return('add', el[0], count_prod)
                    else:
                        print(f'Выбранное количество превышает количество товара на складе {pr_cnt}.')
                        break
                elif a == '2':    #кнопка пролистать
                    break
                elif a == '3':
                    return ('cart',)
                elif a == '4':
                    return ('exit',)


class Cart:
    def __init__(self, db):
        self.db = db
        self.cursor = db.cursor
        self.basket = []

    def add_product(self, name, count_product):
        self.basket.append((name, count_product))
        return self.basket

    def clean(self, cart):
        self.basket = cart
        self.basket.clear()
        return self.basket

class Payment:
    def __init__(self, db, user_name):
        self.db = db
        self.cursor = db.cursor
        self.user_name = user_name
        self.total = 0

    def pay(self, cart):
        self.cursor.execute('SELECT user_id FROM users WHERE user_name=?', (self.user_name,))  #ищем айди пользователя
        user_id = self.cursor.fetchone()[0]
        self.total = 0
        self.cursor.execute('SELECT balance FROM users WHERE user_name=?', (self.user_name,))
        self.balance = self.cursor.fetchone()[0]
        for product, count in cart:
            self.cursor.execute('SELECT product_price FROM products WHERE product_name=?', (product,))
            product_price = self.cursor.fetchone()[0]

            self.total += count * product_price

        if self.balance >= self.total:
            self.balance = self.balance - self.total
            self.cursor.execute('UPDATE users SET balance=? WHERE user_name=?', (self.balance, self.user_name,))
            for product, count in cart:
                self.cursor.execute('SELECT product_id FROM products WHERE product_name=?', (product,))  #ищем айди продукта
                id_pr = self.cursor.fetchone()[0]

                self.cursor.execute('UPDATE products SET product_amount=product_amount-? WHERE product_name=? AND product_amount>= ?', (count, product, count,))
                self.cursor.execute('INSERT INTO orders(user_id, product_id, count_product, date_order)' \
                                    'VALUES (?,?,?,CURRENT_TIMESTAMP)', (user_id, id_pr, count, ))
                self.cursor.execute('SELECT product_price FROM products WHERE product_name=?', (product,))
                product_price = self.cursor.fetchone()[0]

            print('-' * 20)
            print('Успешно.')
            print(*map(lambda el: el, cart), sep='\n')
            print(f'Итого: {self.total} руб.')
            print('-' * 20)
            self.db.commit()
            cart.clear()
            return ('successfully',)

        else:
            print('Недостаточно средств на счету для покупки.' \
                  f'Сумма покупки: {self.total}' \
                  f'Доступно: {self.balance}' \
                  'Хотите пополнить счет? 1 - пополнить счет, 2 - отменить покупку')
            while True:
                n = input() #кнопка пополнить счет или нет
                if n == '1': #переход на пополнение
                    return ('add_balance',)
                elif n == '2': #отмена покупки
                    return ('cancel',)

class AppShop:
    def __init__(self):
        self.db = DataBase()
        self.user = Authorization(self.db)
        self.user_name = None
        self.start()

    def start(self):
        print(f'Добро пожаловать "Vibe Shop"!\nВойти {'' * 20} Зарегистрироваться')
        action = input().lower()
        if action == 'войти':
            self.user_name = self.user.login()
        elif action == 'зарегистрироваться':
            self.user_name = self.user.registr()
        else:
            print('Неккоректный выбор!\nПожалуйста, введите корректный выбор.')
            raise IncorrectInput()
        user_account = PersonalAccount(self.db, self.user_name)
        self.menu(user_account)

    def menu(self, user_account):
        while True:
            print('Личный кабинет - 1', '' * 20, 'Каталог - 2', 'Выход - 3')
            choice = input().lower()
            if choice == '1':
                while True:
                    act = input('Выберите 1показать баланс, 2пополнить, 3показать заказы, 4 - назад')
                    if act == '1':
                        user_balance = user_account.get_balance()
                    elif act == '2':
                        user_balance = user_account.add_balance()
                    elif act == '3':
                        user_orders = user_account.my_orders()
                    elif act == '4':
                        break
                    else:
                        print('Неккоректный выбор!\nПожалуйста, введите корректный выбор.')
                        raise IncorrectInput()
            elif choice == '2':
                catalog = Catalog(self.db)
                cart = Cart(self.db)
                pay = Payment(self.db, self.user_name)
                in_catalog = True

                while in_catalog:
                    result = catalog.show()

                    if result[0] == 'add':
                        _, name_product, product_count = result
                        cart.add_product(name_product, product_count)

                    elif result[0] == 'cart':
                        res = pay.pay(cart.basket)

                        if res[0] == 'add_balance':
                            user_account.add_balance()
                            continue

                        elif res[0] == 'cancel':
                            cart.clean(cart.basket)
                            in_catalog = False

                        elif res[0] == 'successfully':
                            in_catalog = False

                    elif result[0] == 'exit':
                        in_catalog = False

            elif choice == '3':
                break
            else:
                print('Неккоректный выбор!\nПожалуйста, введите корректный выбор.')
                raise IncorrectInput()
        self.db.database.close()

app = AppShop()

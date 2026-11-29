from flask import Flask, render_template, request, redirect, url_for, session
import database
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "alsirgj55siiehgh"
UPLOAD_FOLDER = "static/aploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
secret_key_user = "lolemo555999"





@app.route("/")
def index():
    products = database.get_products()
    type_products = database.get_all_type_products()
    selected_type = request.args.get("type_products")
    cur_type = request.args.get("type_products")
    cart = session.get("cart", {})
    cart = database.validate_cart(cart)
    cart_count = len(cart)

    if selected_type == "all" or selected_type == None:
        products = database.get_products()
    else:
        products = database.get_type_products(selected_type)

    print(selected_type)
    return render_template("index.html", products=products, type_products=type_products, cart=cart, cart_count=cart_count, type_user=session.get("type_user"), user_id=session.get("user_id"), cur_type=cur_type)
    

@app.route("/add_product", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        # получить данные из формы
        name = request.form['name']
        price = float(request.form['price'])
        type_products = request.form['type_products']
        description = request.form.get('description')
        image = request.files.get('image')

        #сохрвнить зображения
        filename = secure_filename(image.filename)
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        image.save(image_path)

        #берем ID пользователя
        user_id = session["user_id"]
        #создать запись в БД
        database.add_product(name, price, type_products, user_id, description, image_path)
        return redirect(url_for('index'))
    else:
        return render_template("add_product.html")
    
@app.route("/product/<int:product_id>")
def product(product_id):
    product = database.get_product_by_id(product_id)

    if  "user_id" not in session:
        return redirect(url_for("login_page"))
    else:
        type_user = session["type_user"]
    
    if product:
        return render_template("product.html", product=product, type_user=type_user )
    else:
        return redirect(url_for('index'))

@app.route("/delete_product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    product = database.get_product_by_id(product_id)

    if not product:
        return redirect(url_for("index"))
    
    user_id = session["user_id"]
    type_user = session["type_user"]

    if product["user_id"] == user_id or type_user == "super_admin":
        database.delete_product(product_id)
    
    return redirect(url_for('index'))

@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):

    '''
    { id: count, id2: count2 }
    '''
    product_id = str(product_id)
    cart = session.get("cart", {})
    cart = database.validate_cart(cart)
    

    if product_id in cart:
        cart[product_id] += 1
    else:
        cart[product_id] = 1
    
    session["cart"] = cart

    return redirect(url_for('index'))

@app.route("/cart", methods=["GET"])
def cart():
    cart = session.get("cart", {})
    cart = database.validate_cart(cart)
    render_cart=[]
    cart_summa = 0
    for product in cart:
        product_info = database.get_product_by_id(int(product))
        product_count = cart[product]
        cart_summa += product_count * product_info["price"]
        render_cart.append(
            {
                "product_info": product_info,
                "count": product_count
            }
        )

    return render_template("cart.html", cart=render_cart, cart_summa=cart_summa)

@app.route("/change_cart_product_amount", methods=["POST"])
def change_cart_product_amount():
    product_id = request.form["product_id"]
    action = request.form["action"]
    cart = session.get("cart", {})
    cart = database.validate_cart(cart)

    if action == "plus":
        cart[str(product_id)] += 1
    else:
        cart[str(product_id)] -= 1
        if cart[str(product_id)] <= 0:
            del cart[str(product_id)]
    
    session["cart"] = cart
    return redirect(url_for("cart"))

# пользователь
@app.route("/register", methods=["POST", "GET"])
def regster_page():
    if request.method == "GET":
        return render_template("register.html")
    else:
        login = request.form["login"]
        pass1 = request.form["pass1"]
        pass2 = request.form["pass2"]
        type_user = request.form["type_user"]
        key = request.form["key"]
        errors = []

        if type_user == "3":
            if key != secret_key_user:
              errors.append("А нельзя так! Неверный ключ.")

        # проверка на существующего пользователя
        if database.check_user_exists(login):
            errors.append("Такой пользователь уже существует")

        # проверка на одинаковые пароли
        if pass1 != pass2:
            errors.append("Пароли не совпадают")

        # проверка на качество пароля
        if len(pass1) < 8:
            errors.append("Длина пароля должна быть больше 8 символов")
            
        # проверка на регистрацию
        if len(errors) == 0:
            # регистрация
            database.add_user(login, pass1, type_user)
            return render_template("success_register.html")
        else:
            print(errors)
            return render_template("register.html", errors=errors)

@app.route("/admin")
def admin_page():
    users = database.get_users()

    return render_template("admin.html", users=users)

@app.route("/login", methods=["POST", "GET"])
def login_page():
    if request.method == "GET":
        return render_template("login.html")
    else:
        login = request.form["login"]
        password = request.form["password"]
        user = database.auth_user(login, password)
        if user:
            print("Успешный вход")
            session["user_id"] =  user["id"]
            session["login"] = user["login"]
            session["type_user"] = user["type_user"]
            
            
            return redirect(url_for("index"))
            
        else:
            print("Неуспешный вход")
            return render_template("login.html", errors=["Неверный логин или пароль"])

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/profile/<int:user_id>")
def profile(user_id):
    user = database.get_user_by_id(user_id)
    user_id =session["user_id"]
    if "user_id" not in session:
        return redirect(url_for('login_page'))
    else:
        return render_template("profile.html", user=user)

@app.route("/register_or_login")
def register_or_login():
    return render_template('register_or_login.html')
    
   
@app.context_processor
def utility_processor():
    def get_cart_count():
        cart = session.get("cart", {})
        cart = database.validate_cart(cart)
        return len(cart)
    return dict(cart_count=get_cart_count())
    
    
@app.route("/super_admin/users")
def admin_users():

    type_user = session.get("type_user")

    if type_user != 3:
        return "Нет доступа"
    
    users = database.get_users_with_products()
    return render_template("super_admin_users.html", users = users)

@app.route("/super_admin/delete_user/<int:user_id>", methods=["POST"])
def delete_user(user_id):

    type_user = session.get("type_user")
    current_user_id = session.get("user_id")

    if type_user != 3:
        return "Нет доступа"
    
    products = database.get_products_by_user(user_id)
    
    # удаляем товары
    database.delete_products_by_user(user_id)
    # удаляем пользователя
    database.delete_user(user_id)

    if user_id == current_user_id:
        session.clear()
        return render_template("register_or_login.html")

    return redirect(url_for("admin_users"))

@app.route("/checkout")
def checkout():
    cart = session.get("cart", {})
    if len(cart) == 0:
        return redirect(url_for("cart"))
    
    return render_template("checkout.html", cart = cart, )

@app.route("/clear_cart")
def clear_cart():
    session["cart"] = {}
    return redirect(url_for("index"))


CATEGORY_RU = {
    "electronics": "Электроника",
    "food products": "Продовольственные товары",
    "clothes": "Одежда",
    "shoes": "Обувь",
    "children's products": "Детские товары",
    "care cosmetics": "Уходовая косметика",
    "pet supplies": "Зоотовары",
    "construction and renovation": "Строительство и ремонт",
    "pharmacy": "Аптека",
    "accessories": "Аксессуары",
    "hobby": "Хобби",
}

@app.template_filter("ru_category")
def ru_category(name):
    if not name:
        return name
    return CATEGORY_RU.get(name, name)


if __name__ == "__main__":
    app.run(debug=True)
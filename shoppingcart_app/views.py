from .forms import RegisterForm, ProfileForm, ReviewForm
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from .models import Product, Order, Category, Profile, Review, Wishlist
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.db.models import Q
from django.db.models import Avg
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from decimal import Decimal
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required

@login_required
def delete_order(request, id):

    order = get_object_or_404(Order, id=id, user=request.user)

    if order.status == "Delivered" or order.status == "Cancelled":
        order.delete()

    return redirect('my_orders')

def home(request):
    query = request.GET.get('q')
    category = request.GET.get('category')
    sort = request.GET.get('sort')

    products = Product.objects.all()
    total_products = products.count()

    if query:
        products = products.filter(
            Q(product_name__icontains=query) |
            Q(description__icontains=query)
        )

    if category:
        products = products.filter(category_id=category)

    if sort == "low":
        products = products.order_by('price')

    elif sort == "high":
        products = products.order_by('-price')

    categories = Category.objects.all()

    for product in products:
       if product.original_price and product.original_price > product.price:
        product.discount = int(
            ((product.original_price - product.price) / product.original_price) * 100
        )
    else:
        product.discount = 0

    return render(request, 'home.html', {
        'products': products,
        'categories': categories,
        'total_products': total_products,
    })


@login_required
def product_detail(request, id):

    product = get_object_or_404(Product, id=id)

    reviews = Review.objects.filter(product=product).order_by('-created_at')
    
    average_rating = reviews.aggregate(
    Avg('rating')
)['rating__avg']
    
    discount = 0

    if product.original_price and product.original_price > product.price:
     discount = int(
        ((product.original_price - product.price) / product.original_price) * 100
    )


    if request.method == "POST":

        form = ReviewForm(request.POST)

        if form.is_valid():

            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()

            return redirect('product_detail', id=id)

    else:
        form = ReviewForm()

    return render(request, 'product_detail.html', {
        'product': product,
        'form': form,
        'reviews': reviews,
        'average_rating': average_rating,
        'discount': discount,
    })


def add_to_cart(request, id):

    product = get_object_or_404(Product, id=id)

    cart = request.session.get('cart', {})

    qty = cart.get(str(id), 0)

    if qty < product.stock:
        cart[str(id)] = qty + 1

    request.session['cart'] = cart

    return redirect('cart')

@login_required
def buy_now(request, id):

    product = get_object_or_404(Product, id=id)

    # Purana cart clear
    request.session['cart'] = {}

    # Sirf current product add karo
    request.session['cart'] = {
        str(product.id): 1
    }

    return redirect('checkout')


def cart(request):

    cart = request.session.get('cart', {})

    products = []

    total = 0

    for id, qty in cart.items():

        product = Product.objects.get(id=id)

        product.qty = qty
        product.total_price = product.price * qty

        total += product.total_price

        products.append(product)

    return render(request, 'cart.html', {
        'products': products,
        'total': total
    })


def increase_qty(request, id):

    cart = request.session.get('cart', {})

    product = Product.objects.get(id=id)

    qty = cart.get(str(id), 0)

    if qty < product.stock:
        cart[str(id)] = qty + 1

    request.session['cart'] = cart

    return redirect('cart')


def decrease_qty(request, id):

    cart = request.session.get('cart', {})

    if str(id) in cart:

        cart[str(id)] -= 1

        if cart[str(id)] <= 0:
            del cart[str(id)]

    request.session['cart'] = cart

    return redirect('cart')


def remove_item(request, id):

    cart = request.session.get('cart', {})

    if str(id) in cart:
        del cart[str(id)]

    request.session['cart'] = cart

    return redirect('cart')


@login_required
def checkout(request):

    cart = request.session.get('cart', {})

    if not cart:
        return redirect('home')

    profile, created = Profile.objects.get_or_create(user=request.user)

    products = []
    total = Decimal("0.00")

    for id, qty in cart.items():

        product = Product.objects.get(id=id)

        product.qty = qty
        product.total_price = product.price * qty

        total += product.total_price
        products.append(product)

    discount = Decimal("0.00")
    coupon_message = ""

    if request.method == "POST":

        coupon = request.POST.get("coupon", "").upper().strip()

        # SAVE10 = 10% OFF
        if coupon == "SAVE10":

            discount = total * Decimal("0.10")
            coupon_message = "✅ SAVE10 Applied! You got 10% OFF"

        # SAVE20 = 20% OFF
        elif coupon == "SAVE20":

            discount = total * Decimal("0.20")
            coupon_message = "✅ SAVE20 Applied! You got 20% OFF"

        # FLAT100 = ₹100 OFF
        elif coupon == "FLAT100":

            discount = Decimal("100")
            coupon_message = "✅ FLAT100 Applied! ₹100 OFF"

        # FIRST50 = ₹50 OFF
        elif coupon == "FIRST50":

            discount = Decimal("50")
            coupon_message = "✅ FIRST50 Applied! ₹50 OFF"

        else:

            discount = Decimal("0")
            coupon_message = "❌ Invalid Coupon Code"

        # Discount session me save karo
        request.session["discount"] = str(discount)

    # Session se discount nikalo
    discount = Decimal(request.session.get("discount", "0"))

    # Discount total se zyada na ho
    if discount > total:
        discount = total

    final_total = total - discount

    return render(request, 'checkout.html', {

        'products': products,
        'total': total,
        'discount': discount,
        'final_total': final_total,
        'coupon_message': coupon_message,
        'profile': profile

    })


@login_required
def place_order(request):

    payment_method = request.POST.get('payment_method', 'COD')

    cart = request.session.get('cart', {})

    if not cart:
        return redirect('home')

    # Stock Check
    for id, qty in cart.items():

        product = Product.objects.get(id=id)

        if qty > product.stock:
            return render(request, 'order_failed.html', {
                'product': product
            })

    # Order Create
    for id, qty in cart.items():

        product = Product.objects.get(id=id)

        product.stock -= qty
        product.save()

        discount = Decimal(str(request.session.get("discount", 0)))

        order = Order.objects.create(
            user=request.user,
            product_name=product.product_name,
            product_image=product.image,
            quantity=qty,
            total_price=(product.price * qty) - discount,
            payment_method=payment_method,
            status='Placed'
        )

#         # Email Send
#         send_mail(
#             'Order Confirmed 🎉',

#             f'''
# Hello {request.user.username},

# Your order has been placed successfully.

# Product: {order.product_name}
# Quantity: {order.quantity}
# Total Amount: ₹{order.total_price}
# Payment Method: {order.payment_method}
# Order Status: {order.status}

# Thank you for shopping with us.
# ''',

#             settings.EMAIL_HOST_USER,
#             [request.user.email],
#             fail_silently=False
#         )

    # Empty Cart
    request.session['cart'] = {}

# Discount bhi remove kar do
    request.session['discount'] = 0

    return render(request, 'order_success.html')
        

@login_required
def my_orders(request):

    orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(request, 'orders.html', {
        'orders': orders
    })


@login_required
def generate_invoice(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    response = HttpResponse(
        content_type='application/pdf'
    )

    response[
        'Content-Disposition'
    ] = f'attachment; filename=invoice_{order.id}.pdf'

    p = canvas.Canvas(response)

    p.drawString(100,800,"INVOICE")
    p.drawString(100,770,f"Order ID : {order.id}")
    p.drawString(100,740,f"Product : {order.product_name}")
    p.drawString(100,710,f"Quantity : {order.quantity}")
    p.drawString(100,680,f"Total : ₹{order.total_price}")
    p.drawString(100,650,f"Payment : {order.payment_method}")
    p.drawString(100,620,f"Status : {order.status}")
    p.drawString(100,590,f"Customer : {order.user.username}")

    p.showPage()
    p.save()

    return response

def register(request):

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('login')

    else:

        form = RegisterForm()

    return render(request, 'register.html', {
        'form': form
    })


def user_logout(request):

    logout(request)

    return redirect('home')


@login_required
def my_profile(request):

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        form = ProfileForm(
            request.POST,
            instance=profile
        )

        if form.is_valid():

            form.save()

            return redirect('my_profile')

    else:

        form = ProfileForm(
            instance=profile
        )

    return render(request, 'profile.html', {
        'form': form
    })


@login_required
def cancel_order(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if order.status == "Placed":

        order.status = "Cancelled"
        order.save()

    return redirect('orders')

@login_required
def add_to_wishlist(request, id):

    product = get_object_or_404(Product, id=id)

    Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    return redirect('product_detail', id=id)

@login_required
def my_wishlist(request):

    wishlist = Wishlist.objects.filter(
        user=request.user
    )

    return render(request, 'wishlist.html', {
        'wishlist': wishlist
    })

@login_required
def remove_from_wishlist(request, id):

    wishlist_item = get_object_or_404(
        Wishlist,
        user=request.user,
        product_id=id
    )

    wishlist_item.delete()

    return redirect('my_wishlist')

def search_suggestions(request):

    query = request.GET.get('term', '')

    products = Product.objects.filter(
        product_name__icontains=query
    )[:5]

    data = []

    for product in products:
        data.append({
            'id': product.id,
            'name': product.product_name,
        })

    return JsonResponse(data, safe=False)

@login_required
def delete_order(request, id):

    try:
        order = Order.objects.get(id=id)
    except Order.DoesNotExist:
        return HttpResponse("Order Not Found")

    if order.user != request.user:
        return HttpResponse("This order belongs to another user.")

    if order.status in ["Delivered", "Cancelled"]:
        order.delete()

    return redirect('orders')
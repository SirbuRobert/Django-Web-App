// static/magazin/js/cart.js

class CartManager {
    constructor() {
        this.CART_STORAGE_KEY = 'shopping_cart';
        this.initializeCart();
        this.setupEventListeners();
    }

    initializeCart() {
        if (!localStorage.getItem(this.CART_STORAGE_KEY)) {
            localStorage.setItem(this.CART_STORAGE_KEY, JSON.stringify([]));
        }
        this.updateCartDisplay();
        this.updateCartBadge();
    }

    setupEventListeners() {
        window.addEventListener('storage', () => {
            this.updateCartDisplay();
            this.updateCartBadge();
        });
    }

    async addToCart(productId, productType) {
        try {
            const quantityInput = document.getElementById(`quantity-${productId}`);
            const quantity = parseInt(quantityInput?.value || 1);
            
            const response = await fetch('/magazin/cart/add/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    product_id: productId,
                    product_type: productType,
                    quantity: quantity
                })
            });

            const data = await response.json();
            if (data.success) {
                const cart = this.getCart();
                const existingItem = cart.find(item => 
                    item.id === productId && item.type === productType
                );

                const newItem = {
                    id: productId,
                    type: productType,
                    name: data.product_name,
                    price: data.product_price,
                    quantity: quantity,
                    max_stock: data.stock_count
                };

                if (existingItem) {
                    existingItem.quantity += quantity;
                    if (existingItem.quantity > existingItem.max_stock) {
                        existingItem.quantity = existingItem.max_stock;
                    }
                } else {
                    cart.push(newItem);
                }

                this.saveCart(cart);
                this.showNotification('Produsul a fost adăugat în coș');
            } else {
                this.showNotification(data.message || 'Eroare la adăugarea în coș', 'danger');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showNotification('Eroare la adăugarea în coș', 'danger');
        }
    }

    getCart() {
        return JSON.parse(localStorage.getItem(this.CART_STORAGE_KEY) || '[]');
    }

    saveCart(cart) {
        localStorage.setItem(this.CART_STORAGE_KEY, JSON.stringify(cart));
        this.updateCartDisplay();
        this.updateCartBadge();
    }

    updateQuantity(productId, productType, newQuantity) {
        const cart = this.getCart();
        const item = cart.find(item => 
            item.id === productId && item.type === productType
        );

        if (item) {
            newQuantity = Math.max(1, Math.min(newQuantity, item.max_stock));
            item.quantity = newQuantity;
            this.saveCart(cart);
        }
    }

    removeItem(productId, productType) {
        let cart = this.getCart();
        cart = cart.filter(item => !(item.id === productId && item.type === productType));
        this.saveCart(cart);
        this.showNotification('Produs eliminat din coș');
    }

    updateCartDisplay() {
        const cart = this.getCart();
        const cartItemsDiv = document.getElementById('cart-items');
        const totalItemsSpan = document.getElementById('total-items');
        const totalPriceSpan = document.getElementById('total-price');

        if (!cartItemsDiv) return; // Ne aflăm pe altă pagină

        cartItemsDiv.replaceChildren();
        let totalItems = 0;
        let totalPrice = 0;

        cart.forEach(item => {
            totalItems += item.quantity;
            totalPrice += item.price * item.quantity;

            const itemDiv = document.createElement('div');
            itemDiv.className = 'col-md-4 mb-4';

            const card = document.createElement('div');
            card.className = 'card';
            const body = document.createElement('div');
            body.className = 'card-body';

            const title = document.createElement('h5');
            title.className = 'card-title';
            title.textContent = item.name;

            const text = document.createElement('p');
            text.className = 'card-text';
            text.append(`Preț: ${item.price} RON`, document.createElement('br'), 'Cantitate: ');

            const group = document.createElement('div');
            group.className = 'input-group input-group-sm';
            group.style.maxWidth = '150px';

            const minus = document.createElement('button');
            minus.className = 'btn btn-outline-secondary';
            minus.type = 'button';
            minus.textContent = '-';
            minus.addEventListener('click', () => this.updateQuantity(item.id, item.type, item.quantity - 1));

            const input = document.createElement('input');
            input.type = 'number';
            input.className = 'form-control text-center';
            input.value = item.quantity;
            input.min = 1;
            input.max = item.max_stock;
            input.addEventListener('change', () => this.updateQuantity(item.id, item.type, parseInt(input.value) || 1));

            const plus = document.createElement('button');
            plus.className = 'btn btn-outline-secondary';
            plus.type = 'button';
            plus.textContent = '+';
            plus.addEventListener('click', () => this.updateQuantity(item.id, item.type, item.quantity + 1));

            group.append(minus, input, plus);

            const remove = document.createElement('button');
            remove.className = 'btn btn-danger';
            remove.textContent = 'Șterge';
            remove.addEventListener('click', () => this.removeItem(item.id, item.type));

            body.append(title, text, group, remove);
            card.appendChild(body);
            itemDiv.appendChild(card);
            cartItemsDiv.appendChild(itemDiv);
        });

        if (totalItemsSpan) totalItemsSpan.textContent = totalItems;
        if (totalPriceSpan) totalPriceSpan.textContent = `${totalPrice.toFixed(2)} RON`;
    }

    updateCartBadge() {
        const badge = document.querySelector('#cart-icon .badge');
        if (badge) {
            const cart = this.getCart();
            const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);
            badge.textContent = totalItems;
        }
    }

    sortByName() {
        const cart = this.getCart();
        cart.sort((a, b) => a.name.localeCompare(b.name));
        this.saveCart(cart);
    }

    sortByPrice() {
        const cart = this.getCart();
        cart.sort((a, b) => a.price - b.price);
        this.saveCart(cart);
    }

    getCsrfToken() {
        const name = 'csrftoken';
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    showNotification(message, type = 'success') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 1050;';
        const closeButton = document.createElement('button');
        closeButton.type = 'button';
        closeButton.className = 'btn-close';
        closeButton.setAttribute('data-bs-dismiss', 'alert');
        closeButton.setAttribute('aria-label', 'Close');
        alertDiv.append(message, closeButton);
        document.body.appendChild(alertDiv);
        setTimeout(() => alertDiv.remove(), 3000);
    }
}

// Inițializare
const cartManager = new CartManager();
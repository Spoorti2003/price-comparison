import streamlit as st
import requests
from bs4 import BeautifulSoup
from fuzzywuzzy import fuzz, process
import re
import random
import time

# Page config
st.set_page_config(page_title="Price Comparison", page_icon="🛒", layout="wide")

# List of User Agents to rotate
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
]

def get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }

# Function to authenticate users
def authenticate(username, password):
    return username == "admin" and password == "password123"

# Function to fetch data from Amazon
def fetch_amazon_data(product_name):
    products = []  # Initialize BEFORE try block
    url = f"https://www.amazon.in/s?k={product_name.replace(' ', '+')}"
    
    try:
        time.sleep(random.uniform(1, 2))  # Small delay to avoid blocking
        response = requests.get(url, headers=get_headers(), timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")

        product_divs = soup.find_all("div", {"data-component-type": "s-search-result"})
        for product in product_divs[:10]:
            try:
                title = product.h2.text.strip() if product.h2 else None
                if not title:
                    continue
                price = product.find("span", "a-price-whole")
                price = price.text.strip() if price else "N/A"
                image = product.find("img")
                image = image['src'] if image else None
                link = product.h2.find("a")
                link = "https://www.amazon.in" + link['href'] if link else "#"
                rating = product.find("span", {"class": "a-icon-alt"})
                rating = rating.text.strip() if rating else "No rating"
                products.append({
                    "title": title,
                    "price": price,
                    "image": image,
                    "link": link,
                    "rating": rating,
                    "source": "Amazon"
                })
            except Exception:
                continue
    except requests.exceptions.HTTPError as e:
        st.warning(f"Amazon may be blocking requests. Try again later. ({e})")
    except Exception as e:
        st.error(f"Error fetching Amazon data: {e}")
    
    return products

# Function to fetch data from Snapdeal
def fetch_snapdeal_data(product_name):
    products = []  # Initialize BEFORE try block
    url = f"https://www.snapdeal.com/search?keyword={product_name.replace(' ', '%20')}"
    
    try:
        time.sleep(random.uniform(1, 2))
        response = requests.get(url, headers=get_headers(), timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")

        product_divs = soup.find_all("div", {"class": "product-tuple-listing"})
        for product in product_divs[:10]:
            try:
                title_tag = product.find("p", {"class": "product-title"})
                price_tag = product.find("span", {"class": "lfloat product-price"})
                image_tag = product.find("img", {"class": "product-image"})
                link_tag = product.find("a", {"class": "dp-widget-link"})

                if title_tag and price_tag and link_tag:
                    title = title_tag.text.strip()
                    price = price_tag.text.strip().replace("Rs. ", "")
                    image = image_tag.get('src') if image_tag else None
                    link = link_tag['href']
                    products.append({
                        "title": title,
                        "price": price,
                        "image": image,
                        "link": link,
                        "rating": "N/A",
                        "source": "Snapdeal"
                    })
            except Exception:
                continue
    except requests.exceptions.HTTPError as e:
        st.warning(f"Snapdeal may be blocking requests. Try again later. ({e})")
    except Exception as e:
        st.error(f"Error fetching Snapdeal data: {e}")
    
    return products

# Function to normalize product titles
def normalize_title(title):
    title = title.lower()
    title = re.sub(r'[^\w\s]', '', title)
    return title.strip()

# Function to find common products using fuzzy matching
def find_common_products(amazon_products, snapdeal_products):
    if not amazon_products or not snapdeal_products:
        return []
    
    amazon_titles = {normalize_title(p['title']): p for p in amazon_products}
    common_products = []
    
    for snap_product in snapdeal_products:
        snap_title = normalize_title(snap_product['title'])
        match = process.extractOne(snap_title, amazon_titles.keys(), scorer=fuzz.token_set_ratio)
        if match and match[1] > 50:
            common_products.append({
                "amazon": amazon_titles[match[0]],
                "snapdeal": snap_product
            })
    
    return common_products

# Main App
def main():
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    # Login Section
    if not st.session_state.logged_in:
        st.title("Login to Price Comparison")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")

            if st.button("Login", use_container_width=True):
                if authenticate(username, password):
                    st.success("✅ Logged in successfully!")
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password!")
            
            st.info("Demo credentials: admin / password123")
    
    # Main App Section
    else:
        col1, col2 = st.columns([6, 1])
        with col1:
            st.title("🛒 Compare Product Prices")
            st.markdown("Compare prices between **Amazon** and **Snapdeal**")
        with col2:
            if st.button("Logout"):
                st.session_state.logged_in = False
                st.rerun()

        product_name = st.text_input("🔍 Enter product name", placeholder="e.g., wireless earbuds")

        if st.button("Compare Prices", type="primary", use_container_width=True):
            if product_name:
                with st.spinner("🔄 Fetching prices... (this may take a few seconds)"):
                    amazon_products = fetch_amazon_data(product_name)
                    snapdeal_products = fetch_snapdeal_data(product_name)
                    common_products = find_common_products(amazon_products, snapdeal_products)

                tab1, tab2, tab3 = st.tabs(["📦 Amazon", "🛍️ Snapdeal", "🔄 Common Products"])

                with tab1:
                    if amazon_products:
                        for p in amazon_products:
                            with st.container():
                                col1, col2 = st.columns([1, 3])
                                with col1:
                                    if p['image']:
                                        st.image(p['image'], width=120)
                                with col2:
                                    st.markdown(f"**[{p['title'][:80]}...]({p['link']})**")
                                    st.write(f"💰 ₹{p['price']}")
                                    st.write(f"⭐ {p['rating']}")
                                st.divider()
                    else:
                        st.warning("No products found on Amazon. Amazon may be blocking requests.")

                with tab2:
                    if snapdeal_products:
                        for p in snapdeal_products:
                            with st.container():
                                col1, col2 = st.columns([1, 3])
                                with col1:
                                    if p['image']:
                                        st.image(p['image'], width=120)
                                with col2:
                                    st.markdown(f"**[{p['title'][:80]}...]({p['link']})**")
                                    st.write(f"💰 ₹{p['price']}")
                                st.divider()
                    else:
                        st.warning("No products found on Snapdeal.")

                with tab3:
                    if common_products:
                        for item in common_products:
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("### Amazon")
                                if item['amazon']['image']:
                                    st.image(item['amazon']['image'], width=120)
                                st.write(f"**{item['amazon']['title'][:60]}...**")
                                st.write(f"💰 ₹{item['amazon']['price']}")
                            with col2:
                                st.markdown("### Snapdeal")
                                if item['snapdeal']['image']:
                                    st.image(item['snapdeal']['image'], width=120)
                                st.write(f"**{item['snapdeal']['title'][:60]}...**")
                                st.write(f"💰 ₹{item['snapdeal']['price']}")
                            st.divider()
                    else:
                        st.info("No matching products found between platforms.")
            else:
                st.warning("Please enter a product name.")

if __name__ == "__main__":
    main()
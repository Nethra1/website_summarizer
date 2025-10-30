from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time

def extract_text_with_selenium(url, wait_time=3, max_scrolls=2):
    """
    Extract visible text and title from a JS-heavy webpage using Selenium,
    scrolling up to `max_scrolls` times (default: 5).
    """

    # Chrome options (headless = no UI)
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    # Start Chrome
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    print(f"🌐 Loading page: {url} and driver url: {driver.current_url}")
    driver.get(url)
    time.sleep(wait_time)  # initial wait for JS load

    # Get initial scroll height
    last_height = driver.execute_script("return document.body.scrollHeight")

    # Scroll up to max_scrolls times
    for i in range(max_scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(wait_time)  # wait for new content to load
        new_height = driver.execute_script("return document.body.scrollHeight")
        print(f"📜 Scroll iteration {i+1}/{max_scrolls}")

        # Break if no more content loaded
        if new_height == last_height:
            print("✅ Reached end of page (no more content).")
            break
        last_height = new_height

    # Parse rendered HTML
    html = driver.page_source
    driver.quit()

    soup = BeautifulSoup(html, "html.parser")

    # Extract title
    title = soup.title.string.strip() if soup.title and soup.title.string else "No title found"

    # Extract clean body text
    if soup.body:
        for tag in soup.body(["script", "style", "img", "input"]):
            tag.decompose()
        text = soup.body.get_text(separator="\n", strip=True)
    else:
        text = ""

    return {
        "title": title,
        "text": text
    }


# Example usage
if __name__ == "__main__":
    url = "https://www.food.com/recipe/creamy-garlic-penne-pasta-43023"  
    result = extract_text_with_selenium(url, wait_time=2, max_scrolls=2)

    print(f"\n📄 Page Title: {result['title']}")
    # print("\n📝 Cleaned Text Preview:")
    print(result["text"])

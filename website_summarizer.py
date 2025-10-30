import os
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.markdown import Markdown
from scraper import extract_text_with_selenium


console = Console()
load_dotenv(override=True)
gpt_api_key = os.getenv("OPENAI_API_KEY")

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

openai = OpenAI()
gemini = OpenAI(base_url=GEMINI_URL, api_key=os.getenv("GEMINI_API_KEY"))

# Choose the model to use for the chat completion
def chatCompletion(model, messages):
    if model == "gemini":
        return gemini.chat.completions.create(
            model="gemini-2.5-pro",
            messages=messages
        )
    else:
        return openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )

# Create the messages for the summarizer
def message_for_summarizer(content):
    return [
    {
        "role": "system",
        "content": "You are an expert in summarizing the recipe content given by the user. You have 15+ years of experience as a multicuisine chef and making it easy to understand the recipe in short. If the content is anything else apart from food recipe, just say you cannot summarize the other content"
    },
    {
        "role": "user",
        "content": "Summarize the following website recipe content: \n\n" + content
    }
]

# Summarize the website
def summarize_website(url):
    content = extract_text_with_selenium(url)
    messages = message_for_summarizer(content["text"])
    response = chatCompletion("gemini", messages)
    return response.choices[0].message.content

def main():
    url = "https://www.food.com/recipe/creamy-garlic-penne-pasta-43023"
    summary = summarize_website(url)
    console.print(Markdown(summary))

if __name__ == "__main__":
    main()
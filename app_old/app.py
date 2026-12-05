
from flask import Flask

app = Flask(__name__)

@app.route("/")
def home():
    return "<h1>💎 Welcome to Diamond Zone!</h1><p>Your website is working, bro!</p>"

if __name__ == "__main__":
    app.run(debug=True)

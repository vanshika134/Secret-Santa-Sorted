
import os
import requests
from pathlib import Path
from dotenv import load_dotenv
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, abort
)

load_dotenv(Path(__file__).with_name(".env"))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

LAMBDA_URL = os.environ.get("LAMBDA_URL", "").strip()
API_KEY = os.environ.get("API_KEY", "").strip()



def lambda_call(action, **data):
    """Send a request to the AWS Lambda Function URL."""

    if not LAMBDA_URL:
        raise RuntimeError("LAMBDA_URL is missing in .env")

    if not API_KEY:
        raise RuntimeError("API_KEY is missing in .env")

    payload = {"action": action, **data}

    try:
        result = requests.post(
            LAMBDA_URL,
            json=payload,
            headers={"x-api-key": API_KEY},
            timeout=20
        )
    except requests.RequestException as e:
        raise RuntimeError(f"Could not connect to AWS: {e}")

    try:
        response_data = result.json()
    except ValueError:
        raise RuntimeError(
            f"AWS returned invalid response. HTTP Status: {result.status_code}"
        )

    if isinstance(response_data, dict) and "statusCode" in response_data:
        status = response_data.get("statusCode", 500)
        body = response_data.get("body", {})

        if isinstance(body, str):
            import json
            try:
                body = json.loads(body)
            except ValueError:
                body = {"error": body}
    else:
        status = result.status_code
        body = response_data

    if not isinstance(body, dict):
        body = {"error": str(body)}

    if status >= 400 or result.status_code >= 400:
        raise RuntimeError(
            body.get("error", f"AWS returned HTTP {result.status_code}")
        )

    return body


def show_error(message):
    flash(message, "error")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/create", methods=["GET", "POST"])
def create_exchange():
    if request.method == "POST":
        name = request.form.get("exchange_name", "").strip()
        host = request.form.get("host_name", "").strip()

        try:
            budget = float(request.form.get("budget", ""))
        except ValueError:
            flash("Please enter a valid budget.", "error")
            return render_template("create.html")

        if (
            not name or not host
            or len(name) > 80 or len(host) > 60
            or budget <= 0 or budget > 1000000
        ):
            flash("Please enter valid exchange details.", "error")
            return render_template("create.html")

        try:
            data = lambda_call(
                "create_exchange",
                exchange_name=name,
                host_name=host,
                budget=budget
            )

            code = data["exchange_code"]
            host_token = data["host_token"]

            host_url = url_for(
                "draw",
                exchange_code=code,
                token=host_token
            )

            return render_template(
                "created.html",
                exchange_name=name,
                code=code,
                host_url=host_url
            )

        except (ValueError, RuntimeError, KeyError) as error:
            show_error(str(error))
            return render_template("create.html")

    return render_template("create.html")


@app.route("/join", methods=["GET", "POST"])
def join_exchange():
    if request.method == "POST":
        name = request.form.get("participant_name", "").strip()
        code = request.form.get("exchange_code", "").strip().upper()
        city = request.form.get("city", "").strip()[:80]

        if not name or not code or len(name) > 60:
            flash("Enter a valid name and exchange code.", "error")
            return render_template("join.html")

        try:
            data = lambda_call(
                "join_exchange",
                exchange_code=code,
                participant_name=name,
                city=city
            )

            wishlist_url = url_for(
                "my_details",
                exchange_code=code,
                token=data["participant_token"]
            )

            return render_template(
                "joined.html",
                name=name,
                exchange_name=data["exchange_name"],
                wishlist_url=wishlist_url
            )

        except (ValueError, RuntimeError, KeyError) as error:
            show_error(str(error))
            return render_template("join.html")

    return render_template("join.html")


@app.route("/my-details/<exchange_code>/<token>", methods=["GET", "POST"])
def my_details(exchange_code, token):
    code = exchange_code.upper()

    try:
        if request.method == "POST":
            city = request.form.get("city", "").strip()[:80]
            wishlist = request.form.get("wishlist", "").strip()[:1000]

            lambda_call(
                "save_details",
                exchange_code=code,
                participant_token=token,
                city=city,
                wishlist=wishlist
            )

            flash("Your details have been saved.", "success")
            return redirect(url_for(
                "my_details",
                exchange_code=code,
                token=token
            ))

        person = lambda_call(
            "get_details",
            exchange_code=code,
            participant_token=token
        )

        return render_template(
            "my_details.html",
            person=person,
            token=token,
            exchange_code=code
        )

    except ValueError as error:
        show_error(str(error))
        abort(404)
    except RuntimeError as error:
        show_error(str(error))
        abort(503)


@app.route("/draw/<exchange_code>", methods=["GET", "POST"])
def draw(exchange_code):
    code = exchange_code.upper()
    token = request.args.get("token", "")

    if not token:
        abort(403)

    try:
        exchange = lambda_call(
            "host_dashboard",
            exchange_code=code,
            host_token=token
        )

        participants = exchange.get("participants", [])

        assignments = []
        if exchange.get("draw_done"):
            assignments = [
                {
                    "giver": person["participant_name"],
                    "giver_token": person["participant_token"]
                }
                for person in participants
            ]

        if request.method == "POST" and not exchange.get("draw_done"):
            if len(participants) < 3:
                flash(
                    "At least 3 participants are required to start the draw.",
                    "error"
                )
            else:
                lambda_call(
                    "draw",
                    exchange_code=code,
                    host_token=token
                )
                flash(
                    "Draw completed! Share each participant's private link.",
                    "success"
                )

            return redirect(url_for(
                "draw",
                exchange_code=code,
                token=token
            ))

        return render_template(
            "draw.html",
            exchange=exchange,
            participants=participants,
            assignments=assignments,
            token=token
        )

    except ValueError as error:
        show_error(str(error))
        abort(403)
    except RuntimeError as error:
        show_error(str(error))
        abort(503)


@app.route("/my-match/<exchange_code>/<token>")
def my_match(exchange_code, token):
    code = exchange_code.upper()

    try:
        details = lambda_call(
            "get_details",
            exchange_code=code,
            participant_token=token
        )

        match = lambda_call(
            "my_match",
            exchange_code=code,
            participant_token=token
        )

        if not match.get("draw_done"):
            return render_template(
                "match_pending.html",
                exchange_name=details["exchange_name"]
            )

        row = {
            "receiver": match["receiver_name"],
            "exchange_name": match["exchange_name"],
            "budget": match["budget"],
            "receiver_city": match.get("receiver_city", ""),
            "receiver_wishlist": match.get("receiver_wishlist", "")
        }

        return render_template("my_match.html", row=row)

    except ValueError:
        abort(404)
    except RuntimeError as error:
        show_error(str(error))
        abort(503)


@app.errorhandler(403)
def forbidden(_):
    return render_template(
        "error.html",
        title="Access denied",
        message="This private link is invalid."
    ), 403


@app.errorhandler(404)
def not_found(_):
    return render_template(
        "error.html",
        title="Not found",
        message="The requested page or private link was not found."
    ), 404


@app.errorhandler(503)
def unavailable(_):
    return render_template(
        "error.html",
        title="Service unavailable",
        message="Could not connect to the Secret Santa service. Please try again."
    ), 503


if __name__ == "__main__":
    if not app.secret_key:
        raise RuntimeError("SECRET_KEY is missing from .env")

    app.run(debug=False)

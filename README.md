# Secret Santa Sorted ??

A festive Secret Santa exchange application built with **Python, Flask, AWS Lambda, and Amazon DynamoDB**.

Create an exchange, invite participants, collect their city and wishlist, and generate private Secret Santa matches.

## Features

- Create an exchange with a name and gift budget.
- Generate a unique six-character exchange code.
- Join an exchange as a participant.
- Save participant city and gift wishlist.
- Host dashboard to view participants.
- Randomized one-to-one Secret Santa draw.
- Private match links so participants see only their own assigned receiver.
- Prevent changes after the draw is completed.

## Technology Stack

- Python
- Flask
- HTML and CSS
- AWS Lambda
- Amazon DynamoDB
- AWS Lambda Function URL
- Requests
- python-dotenv

## AWS Architecture

The Flask application sends requests to an AWS Lambda Function URL.

AWS Lambda handles the application actions and stores exchange, participant, and assignment data in Amazon DynamoDB.

API key validation is used for requests between Flask and Lambda.

## Run Locally

1. Clone this repository.
2. Create and activate a virtual environment.

\\\ash
python -m venv venv
\\\

Windows PowerShell:

\\\powershell
venv\\Scripts\\Activate.ps1
\\\

3. Install dependencies:

\\\ash
pip install -r requirements.txt
\\\

4. Create a .env file using .env.example as a reference. Add your own AWS Lambda Function URL, API key, and Flask secret key.

5. Start the application:

\\\ash
python app.py
\\\

6. Open http://127.0.0.1:5000 in your browser.

## Project Structure

\\\	ext
secret_santa_sorted_complete/
+-- app.py
+-- requirements.txt
+-- .env.example
+-- .gitignore
+-- templates/
+-- static/
    +-- style.css
\\\

## Testing

The MVP was tested with three participants. Exchange creation, joining, participant details, host dashboard, random draw, and all three private match links were verified.

AWS Lambda and DynamoDB integration was also tested.

## Security Notes

- Never commit .env, API keys, secret keys, or private participant links.
- Keep the host dashboard link private.
- This is a hackathon MVP, not a production-ready service.
- Additional security hardening and production deployment configuration would be required before public use.

## Hackathon Project

Built for Winter Hacks | Bharat Builds Tour | WeMakeDevs.

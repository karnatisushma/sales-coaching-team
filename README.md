# 🧠 Sales Coaching Generator

This is a web-based application that uses a multi-agent AI system to provide sales coaching based on a call summary. The application generates a discussion between different AI personas and provides both a text transcript and an audio playback of the coaching session.

## Features

-   **Multi-Agent Coaching:** Utilizes four distinct AI agents (`Washi`, `Serene`, `Sensei`, `Compa`) for a well-rounded coaching experience.
-   **Text and Audio Output:** Provides a full transcript of the AI coaching conversation and a multi-voice audio playback.
-   **Interactive Follow-ups:** Allows the user to ask follow-up questions to the 'Compa' (Action Planner) agent.
-   **Web Interface:** Simple and clean user interface built with Flask.

## Project Structure

```
.Business-Coaching-Team/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── static/
│   └── aissyst_logo.png    # Logo image
├── .gitignore              # Files to be ignored by Git
└── README.md               # This file
```

*Note: The `audio_segments/` directory and `full_conversation.mp3` files are generated at runtime.*

## Dependencies

The project uses the following Python libraries:

-   `Flask`
-   `python-dotenv`
-   `openai`
-   `pydub`
-   `autogen`

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/karnatisushma/sales-coaching-team.git
    cd sales-coaching-team
    ```

2.  **Create a virtual environment:**
    ```bash
    python -m venv venv
    ```

3.  **Activate the virtual environment:**
    -   On Windows:
        ```bash
        .\venv\Scripts\activate
        ```
    -   On macOS/Linux:
        ```bash
        source venv/bin/activate
        ```

4.  **Install the dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

5.  **Set up your environment variables:**
    -   Create a file named `.env` in the root of the project.
    -   Add your OpenAI API key to the `.env` file:
        ```
        OPENAI_API_KEY='your-openai-api-key-here'
        ```

## How to Run the Application

1.  **Ensure your virtual environment is activated.**

2.  **Run the Flask application:**
    ```bash
    python app.py
    ```

3.  **Open your web browser** and navigate to `http://127.0.0.1:5000`.

4.  **Paste your sales call summary** into the text area and click "Generate Coaching".

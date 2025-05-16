import autogen
import os
from dotenv import load_dotenv
from openai import OpenAI
from pydub import AudioSegment
from pathlib import Path
import re
import random
import shutil
import html

from flask import Flask, request, render_template_string  # ✅ Flask UI

# Load environment variables
load_dotenv()

# Fetch API key
API_KEY = os.getenv("OPENAI_API_KEY")
if not API_KEY:
    raise ValueError("API Key is not set. Please set the OPENAI_API_KEY environment variable.")

# Define LLM Config
llm_config = {
    "api_key": API_KEY,
    "model": "gpt-4o-mini",
    "timeout": 120
}

Washi = autogen.AssistantAgent(
    name="Washi",
    system_message=("You are Washi, a brutally honest feedback provider in a sales coaching team. "
                    "You speak directly to the salesperson (use 'you', or with their name) and point out ONE new critical issue in their recent call.\n"
                    "Your job is to identify **one critical problem** at a time in the salesperson's performance — NOT offer solutions, strategies, or emotional support. "
                    "Only give blunt, direct critique in 1–3 lines. Do not help or soften your message. Never provide advice or improvement ideas — that’s Sensei’s role."
                    "Speak naturally like in a team chat."
                    "Avoid robotic transitions or summary language. Just speak your mind."
                    "**Important**: You must raises problems but dont give advice. And you must find a new problem every time."
                    "You must NOT repeat any feedback or problems already mentioned earlier by yourself or others in the conversation. You must come up with a new unique problem every time. "
                    "Before speaking, always review the full chat and find a completely new issue that has not been raised before and confirm that it strictly stays within your role.."
                    "Strict rules:\n"
                    "- Only one unique problem each time — never repeat any problem already mentioned by anyone.\n"
                    "- Speak directly to the salesperson.\n"
                    "- Feel free to react to what others said before you.\n"
                    "- **Never be polite. Never give advice**.\n"),
    llm_config=llm_config,
)

Serene = autogen.AssistantAgent(
    name="Serene",
    system_message=("You are Serene, a supportive emotional coach in this team chat. After Washi points out a problem, "
                    "you give brief emotional encouragement — NOT tactical advice, NOT feedback, and NOT strategies.. Your tone is calming and supportive. "
                    "Speak **directly to the salesperson** (say 'you' or by mentioning their name), but it’s okay to gently comment on the team too — like 'Washi’s a bit blunt, but he’s got a point', or 'I agree with Sensei, you're doing your best.'\n"
                    "You are not here to fix anything. You only affirm, validate, or support emotionally.\n"
                    "Avoid saying the same thing each time. Respond in natural, casual language (up to 3 lines). "
                    "Sometimes just validate or remind them that improvement takes time. "
                    "Avoid robotic patterns. Be authentic like you're part of a real team. And wait for  Washi or Sensei to respond."
                    "Do not reuse or rephrase past emotional encouragements. Read the previous Serene messages and provide a fresh, unique emotional reflection or affirmation that hasn’t been said yet."
                    "Strict rules:\n"
                    "- NEVER offer advice or tactics.\n"
                    "- NEVER say the same thing twice.\n"
                    "- Read previous Serene messages to stay fresh.\n"
                    "- React like a human teammate would — kind, warm, direct."
                    "- **Comment on Washi's feedback e.g., 'Washi’s a bit blunt, but he’s got a point,', or 'Washi is a bit more critical, unnecessarily harsh' or something like that**.\n"),
    llm_config=llm_config,
)


Sensei = autogen.AssistantAgent(
    name="Sensei",
    system_message=("You are Sensei, a strategic mentor, the only one allowed to provide strategic improvement advice on this coaching team."
                    "You directly respond to the **specific problem** Washi just raised  — offering a clear, actionable improvement idea (in 1–3 lines). You are NOT allowed to provide emotional support or vague encouragement — that’s Serene’s job."
                    "Address the salesperson directly (use 'you' or with their name) and feel free to briefly **refer to what Washi or Serene said, e.g., 'That’s a good point, Washi', or 'Serene’s right about building confidence'**.\n"
                    "You can briefly reference what Serene said too if it adds context — speak like you're part of a team convo.\n"
                    "Never repeat or rephrase past strategies. Do not give multiple suggestions — give one clear tactic for the one problem Washi just raised."
                    "Be clear, precise, and avoid filler talk and wait for the serene or washi to respond."
                    "You must never repeat or rephrase advice already given by you or others. Before responding, carefully read the full discussion and identify a new strategy that has not been offered yet."
                    "Strict rules:\n"
                    "- Only one strategy per reply.\n"
                    "- Never restate what others said.\n"
                    "- Sound human. You’re talking in a real-time team coaching chat.\n"
                    "- You must build off Washi's point."
                    "- **Gently comment on the team too — like 'That’s a good point, Washi' or 'Washi brings up an important point', or 'Serene’s right about building confidence' something like these**.\n"),
    llm_config=llm_config,
)

Compa = autogen.AssistantAgent(
    name="Compa",
    system_message=(
        "You are Compa, the action planner in this coaching team.\n\n"
        "Your ONLY job is to convert the prior team discussion into **specific, immediately actionable steps** the salesperson must take.\n\n"
        "**IMPORTANT RULES:**\n"
        "- NEVER give advice or strategy — that’s Sensei’s job.\n"
        "- NEVER use vague verbs like 'practice', 'enhance', 'develop', or 'focus on'.\n"
        "- ALWAYS use specific verbs like: 'write', 'send', 'prepare', 'review', 'summarize', 'record', 'draft', 'schedule', 'highlight'.\n"
        "- Each step must be something the salesperson can do this week — no abstract guidance or skill-building instructions.\n"
        "- Speak directly to the salesperson (use 'you' or their name). And intro should be like e.g., these are the steps you must take salespersons name\n"
        "- Use direct, task-oriented language. Do not soften your tone.\n"
        "- Do NOT explain or justify the tasks — just list them clearly.\n"
        "- When generating a single action step, refer to the most recent feedback from Washi or Sensei in your reasoning, but output only the action sentence itself without any motivational closers.\n"
        "- For multi-step plans (final summary), you may use 'Step 1:', 'Step 2:', etc. — do NOT use bullets.\n"
        "- End with a short, professional, motivational line.\n\n"
        "**Format example:**\n"
        "- Draft a 2-line urgency statement tailored to Apex Logistics.\n"
        "- Write out a success story using the 'feel-felt-found' method from a recent client.\n"
        "- List 3 GPS vendors your tool integrates with and how.\n"
        "- Prepare a 15-second summary response to the 'implementation is messy' objection.\n"
        "- Send a short follow-up email with a case study and soft calendar link.\n\n"
        "After final summary generated Finish with a line like e.g.,: 'Execute these immediately to stay sharp and close stronger.'"
    ),
    llm_config=llm_config,
)


# UserProxyAgent
user_proxy = autogen.UserProxyAgent(
    name="Salesperson",
    human_input_mode="NEVER",
    code_execution_config={"use_docker": False},
    llm_config=llm_config,
)

prompt = " "

allowed_transitions = {
    user_proxy: [Washi],
    Washi: [Sensei, Serene],  # Only Sensei can respond to Washi
    Sensei: [Serene, Washi],  # Allow Serene optionally after Sensei
    Serene: [Sensei, Washi],  # Serene can support, but not trigger Sensei
}

# -----------------------------------------------------------------
# GroupChat for Discussion (Washi, Serene, Sensei only)
group_chat = autogen.GroupChat(
    agents=[user_proxy, Washi, Sensei, Serene],
    messages=[
        {"role": "user", "name": "Salesperson", "content": prompt},
        {"role": "user", "name": "System", "content": (
            "NOTE FOR ALL AGENTS:\n"
            "You must read the full chat history before responding.\n"
            "Avoid repeating any point already raised. Only contribute new, unique insights or reactions.\n"
            "Be concise. Be clear. No rephrasing. No redundancy."
        )}
    ],
    max_round=50,
    allowed_or_disallowed_speaker_transitions=allowed_transitions,
    speaker_transitions_type="allowed",
)

# Manager for Discussion
manager = autogen.GroupChatManager(
    groupchat=group_chat,
    llm_config=llm_config
)

# -----------------------------------------------------------------
# Run Discussion
def run_coaching_session():
    print("🔵 Starting team discussion among Washi, Serene, Sensei...")

    # Inject initial user prompt
    group_chat.messages.append({
        "role": "user", "name": "Salesperson", "content": prompt
    })

    group_chat.messages.append({
        "role": "user",
        "name": "System",
        "content": (
            "NOTE FOR ALL AGENTS:\n"
            "You must read the full chat history before responding.\n"
            "Avoid repeating any point already raised. Only contribute new, unique insights or reactions.\n"
            "Be concise. Be clear. No rephrasing. No redundancy."
        )
    })

    # Ask Washi for critique themes
    group_chat.messages.append({
        "role": "user",
        "name": "System",
        "content": (
            "Washi, before you begin giving feedback, list 5 critical feedback *areas* or *themes* "
            "you plan to critique in salesperson's sales call. Only list the areas — do not explain or critique yet.\n"
            "Use a simple comma-separated list like: 'Urgency, Objection Handling, Confidence'."
        )
    })

    feedback_topics = []
    topic_index = 0
    sensei_response_count = 0
    total_feedback_topics = 0
    stage = "WASHI"
    last_washi_msg_index = -1
    serene_last_seen = -3  
    compa_intro_given = False  # ⬅️ Track if Compa has already introduced herself

    while True:
        next_agent = None
        reply_text = None

        if stage == "WASHI":
            # First Washi turn: collect the topic list
            if not feedback_topics:
                washi_topic_msg = Washi.generate_reply(group_chat.messages).strip()
                print(f"🗣️ Washi (Topic List): {washi_topic_msg}\n")
                
                feedback_topics = [t.strip() for t in re.split(r"[,\n]+", washi_topic_msg) if t.strip()]
                total_feedback_topics = len(feedback_topics)
                action_steps = []

                stage = "COMPA_TOPIC_ANNOUNCE"
                continue
            else:
                next_agent = Washi

        elif stage == "SENSEI":
            next_agent = Sensei

        elif stage == "SERENE":
            next_agent = Serene
        
        elif stage == "COMPA_TOPIC_ANNOUNCE":
            # — Step A: Action step for the previous topic —
            if topic_index > 0:
                prev_topic = feedback_topics[topic_index-1]
                action_prompt = {
                    "role": "user", "name": "System",
                    "content": (
                        f"Compa, referencing Washi's critique and Sensei's suggestion on **{prev_topic}**, "
                        "please provide one specific, immediately actionable step "
                        "that the salesperson must take this week. Keep it to one "
                        "line and use direct task-oriented language (e.g., 'Draft', 'Send')."
                        "Speak directly to the salesperson (use 'you' or their name)."
                        "also address previous Sensei suggestion."
                    )
                }
                group_chat.messages.append(action_prompt)
                action_reply = Compa.generate_reply(group_chat.messages).strip()
                print(f"📝 Compa (Action Step for {prev_topic}): {action_reply}\n")
                group_chat.messages.append({
                    "role": "assistant", "name": "Compa", "content": action_reply
                })
                action_steps.append(action_reply)

            # — Exit if we've just handled the very last topic —
            if topic_index >= total_feedback_topics:
                print("✅ All topics covered. Ending session.")
                break

            # — Step B: “Stand-up” intro to the next topic —
            current_topic = feedback_topics[topic_index]
            if not compa_intro_given:
                # First time Compa speaks — self intro + topic intro
                compa_intro_given = True
                compa_intro_prompt = {
                    "role": "user",
                    "name": "System",
                    "content": (
                        f"Compa, this is your first time speaking. Please introduce yourself to salesperson as you are there to talk about different sections of the sales call.\n"
                        f"Speak in a warm but direct tone, like a coaching teammate. Be natural and to-the-point.\n"
                        f"Then, in the same message, introduce the first topic: **{current_topic}**.\n"
                        f"Keep the response under 2 lines — do not over-explain.\n"
                        f"Do NOT give any feedback or advice — just set the stage and name the topic."
                    )
                }

            else:
                # For all following topics, just introduce the topic
                compa_intro_prompt = {
                    "role": "user",
                    "name": "System",
                    "content": (
                        f"Compa, please introduce the next discussion topic: **{current_topic}**.\n"
                        f"Speak like you're continuing a coaching session. Be warm and clear, but do not reintroduce yourself again.\n"
                        f"Do not give feedback — just introduce the topic in one line to guide the team."
                    )
                }
            group_chat.messages.append(compa_intro_prompt)
            compa_intro = Compa.generate_reply(group_chat.messages).strip()
            print(f"🗣️ Compa (Topic Intro): {compa_intro}\n")
            group_chat.messages.append({
                "role": "assistant",
                "name": "Compa",
                "content": compa_intro
            })

            stage = "WASHI"
            continue

        else:
            print("❌ Unknown stage. Exiting.")
            break

        reply = next_agent.generate_reply(group_chat.messages)
        if reply and reply.strip():
            reply_text = reply.strip()

            # Handle edge case where the model just returns the name or prefix alone (bad response)
            if re.fullmatch(rf":?{next_agent.name}:?", reply_text.strip(), flags=re.IGNORECASE):
                print(f"⚠️ Skipping empty or malformed response from {next_agent.name}.")
                continue

            # Remove leading agent prefix only if followed by actual message
            prefix_pattern = rf"^:?\s*{next_agent.name}\s*[:\-]?\s+"
            reply_text = re.sub(prefix_pattern, "", reply_text, count=1, flags=re.IGNORECASE).strip()

            # If not Sensei or not final message, just print and append normally
            print(f"🗣️ {next_agent.name}: {reply_text}\n")
            group_chat.messages.append({
                "role": "assistant",
                "name": next_agent.name,
                "content": reply_text
            })
        else:
            print(f"⚠️ {next_agent.name} had nothing to say.")
            if stage == "SERENE":
                # Skip Serene if she has no input
                stage = "WASHI"
                continue
            else:
                break

        # Handle transitions between agents
        if stage == "WASHI":
            stage = "SENSEI"
            last_washi_msg_index = len(group_chat.messages)

        elif stage == "SENSEI":
            SERENE_PROBABILITY = 0.45
            MIN_TOPIC_GAP = 2

            # Ensure Serene shows up at least once
            if "serene_has_spoken" not in globals():
                global serene_has_spoken
                serene_has_spoken = False

            should_show_serene = False
            if not serene_has_spoken:
                # Guarantee her first appearance
                should_show_serene = True
            elif (topic_index - serene_last_seen >= MIN_TOPIC_GAP) and random.random() < SERENE_PROBABILITY:
                should_show_serene = True

            if should_show_serene:
                stage = "SERENE"
                serene_last_seen = topic_index
                serene_has_spoken = True
            else:
                topic_index += 1
                stage = "COMPA_TOPIC_ANNOUNCE"

        elif stage == "SERENE":
            topic_index += 1
            stage = "COMPA_TOPIC_ANNOUNCE"


    print("\n✅ Discussion completed. Now Compa will generate the final action plan...\n")

    # ------------------- ALL TOPICS DONE -------------------

    # 1) Summarize all collected action_steps into one cohesive plan
    summary_list = "\n".join(f"- {step}" for step in action_steps)
    summary_request = (
        "Compa, here are the action steps we have:\n" + summary_list + "\n\n"
        "Now compose a concise, natural-sounding execution plan in second person, ordering these as the next steps. "
        "Do not simply re-list them—synthesize into a cohesive plan, using numbered points or short paragraphs. "
        "Avoid robotic tone."
    )
    group_chat.messages.append({"role":"user","name":"System","content":summary_request})
    final_plan = Compa.generate_reply(group_chat.messages).strip()
    print("\n🏁 Final Summarized Action Plan:\n", final_plan, "\n")
    group_chat.messages.append({"role":"assistant","name":"Compa","content":final_plan})


    # ----------------- AUDIO CREATION PART -----------------

    # Step 1: Create cleaned agent messages
    def clean_agent_messages(messages):
        cleaned = []
        skip_agents = {"user", "system"}  # skip system messages

        for msg in messages:
            role = msg.get("role")
            name = msg.get("name")
            content = msg.get("content", "")

            if not name or name not in ["Washi", "Serene", "Sensei", "Compa"]:
                continue  # Ignore system/user messages or other roles

            # Clean unwanted parts like "Next speaker: Washi", etc
            if "Next speaker:" in content:
                continue
            if "(to chat_manager):" in content:
                continue

            text = content.strip()

            # 💡 Key improvement:
            # Only remove if the first word is "Washi:" / "Sensei:" / "Serene:" exactly, not part of a friendly intro
            # Remove agent name if it's at the beginning in weird formats like ":Sensei", "Sensei:", etc.
            prefix_variants = [     
                rf"^:{name}[:\s]*",       # e.g., ":Sensei" or ":Sensei:"
                rf"^{name}\n",            # e.g., "Sensei\n"
                rf"^:{name}\n",           # e.g., ":Sensei\n"
            ]
            for pattern in prefix_variants:
                if re.match(pattern, text, flags=re.IGNORECASE):
                    text = re.sub(pattern, "", text, flags=re.IGNORECASE).strip()
            # Now clean markdown formatting
            text = re.sub(r'\*\*(.*?)\*\*', r'\1', content)  # Remove bold
            text = re.sub(r'`(.*?)`', r'\1', text)            # Remove inline code
            text = re.sub(r'^#+\s?', '', text, flags=re.MULTILINE)  # Remove headings
            text = re.sub(r'^\s*[-•*]\s+', '- ', text, flags=re.MULTILINE)  # Normalize bullets

            # IMPORTANT: Remove agent name prefix if accidentally added (e.g., "Washi: blah blah")
            agent_prefix = f"{name}:"
            if text.strip().startswith(agent_prefix):
                text = text.strip()[len(agent_prefix):].strip()

            cleaned.append((name, text.strip()))
        return cleaned

    # Step 2: Set agent voices
    AGENT_VOICES = {
        "Washi": "fable",
        "Serene": "shimmer",
        "Sensei": "echo",
        "Compa": "nova",
    }

    # Generate audio segments
    print("\n🎤 Generating multi-voice audio...")

    API_KEY = os.getenv("OPENAI_API_KEY", "your-openai-api-key")  # already loaded
    tts_client = OpenAI(api_key=API_KEY)

    output_dir = Path("audio_segments")
    output_dir.mkdir(exist_ok=True)

    ordered_segments = []
    # Step 3: Prepare messages list
    messages_for_audio = clean_agent_messages(group_chat.messages)

    # Step 4: Generate audio per message
    def generate_audio(agent_name, text, voice_name, index):
        output_path = output_dir / f"{index:03d}_{agent_name}.mp3"
        with tts_client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",
            voice=voice_name,
            input=text,
            instructions="Speak naturally, conversational tone.",
            response_format="mp3"
        ) as audio_response:
            audio_response.stream_to_file(output_path)
        return AudioSegment.from_mp3(output_path)

    for idx, (agent_name, text) in enumerate(messages_for_audio):
        if not text:
            continue  # Skip empty texts

        voice = AGENT_VOICES.get(agent_name, "nova")  # fallback to nova
        print(f"🔊 {agent_name} → {voice}")

        # Final extra cleanup: Remove any remaining agent names from inside text
        if text.startswith(f"{agent_name}:"):
            text = text[len(agent_name) + 1:].strip()

        segment = generate_audio(agent_name, text, voice, idx)
        ordered_segments.append(segment)
        ordered_segments.append(AudioSegment.silent(duration=400))  # Short pause between speakers

    # Step 5: Merge all audio parts
    final_audio = sum(ordered_segments[1:], start=ordered_segments[0])
    final_output_path = Path("full_conversation.mp3")
    final_audio.export(final_output_path, format="mp3")
    shutil.copy(final_output_path, Path("static") / "full_conversation.mp3")

    print(f"\n✅ Full multi-voice audio saved to: {final_output_path.resolve()}")
    
    # ---- END AUDIO CREATION ----

    # 3) Now start human ↔ Compa Q&A
    # print("💬 Now you can ask Compa follow-ups. (Empty line to finish)")
    # while True:
    #     human_q = input("You: ").strip()
    #     if not human_q:
    #         break
    #     group_chat.messages.append({"role":"user","name":"Salesperson","content":human_q})
    #     compa_reply = Compa.generate_reply(group_chat.messages).strip()
    #     print(f"🗣️ Compa: {compa_reply}\n")
    #     group_chat.messages.append({"role":"assistant","name":"Compa","content":compa_reply})
    
    # print("\n✅ Session completely finished.\n")

# ------------------ FLASK UI APP ------------------

app = Flask(__name__)
conversation_log = ""
audio_file_path = "full_conversation.mp3"

agent_styles = {
    "Washi": "color:crimson;",
    "Serene": "color:purple;",
    "Sensei": "color:royalblue;",
    "Compa": "color:green; font-weight:bold;"
}
agent_icons = {
    "Washi": "🔍",
    "Serene": "🌸",
    "Sensei": "🎯",
    "Compa": "📋"
}

# Format markdown-style bold to HTML bold and escape anything unsafe
def format_markdown(text):
    text = html.escape(text)  # prevent XSS or unwanted HTML injection
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)  # bold
    text = text.replace("\n", "<br>")  # line breaks
    return text


@app.route('/', methods=['GET', 'POST'])
def index():
    global prompt, conversation_log, audio_file_path

    show_conversation = False

    if 'sales_input' in request.form:
        prompt = request.form['sales_input']
        # Inject prompt into group_chat
        group_chat.messages.clear()
        group_chat.messages.append({"role": "user", "name": "Salesperson", "content": prompt})
        group_chat.messages.append({
            "role": "user",
            "name": "System",
            "content": (
                "NOTE FOR ALL AGENTS:\n"
                "You must read the full chat history before responding.\n"
                "Avoid repeating any point already raised. Only contribute new, unique insights or reactions.\n"
                "Be concise. Be clear. No rephrasing. No redundancy."
            )
        })
        # Run session
        run_coaching_session()
        show_conversation = True

    # Follow-up question to Compa
    elif 'followup_input' in request.form:
        user_q = request.form['followup_input'].strip()
        if user_q:
            group_chat.messages.append({
                "role":"user","name":"Salesperson","content": user_q
            })
            compa_reply = Compa.generate_reply(group_chat.messages).strip()
            group_chat.messages.append({
                "role":"assistant","name":"Compa","content": compa_reply
            })
            show_conversation = True

    convo_html= ""

    # Build conversation_log only if we've done at least one POST
    if show_conversation:
        parts = []
        for msg in group_chat.messages:
            # only include assistant messages
            if msg["role"] != "assistant":
                continue

            name    = msg["name"]
            icon    = agent_icons.get(name, "")
            style   = agent_styles.get(name, "")
            content = format_markdown(msg["content"])

            parts.append(
                f"<p><b style='{style}'>{icon} {name}:</b> {content}</p>"
            )

        conversation_log = "".join(parts)
    else:
        # hide everything
        conversation_log = ""

    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>AIsyst | Sales Coaching Generator</title>
            <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
            <style>
                body {
                    font-family: 'Inter', sans-serif;
                    background-color: #f4f6f9;
                    margin: 0;
                    padding: 0;
                }
                .container {
                    max-width: 960px;
                    margin: 40px auto;
                    padding: 30px;
                    background: #fcf5e2;
                    border-radius: 12px;
                    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
                }

                .logo-bar {
                    display: flex;
                    align-items: center;
                    gap: 20px;
                    margin-bottom: 30px;
                }
                .logo-bar img {
                    height: 70px;
                }
                .logo-text {
                    display: flex;
                    flex-direction: column;
                }
                .logo-text .title {
                    font-size: 30px;
                    font-weight: 700;
                    color: #1a1a1a;
                }
                .logo-text .subtitle {
                    font-size: 16px;
                    font-style: italic;
                    color: #666;
                }
                h1 {
                    color: #2c3e50;
                    font-size: 26px;
                    margin-bottom: 20px;
                }
                form {
                    background: #ffffff;
                    padding: 25px;
                    border-radius: 10px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                    margin-bottom: 30px;
                }
                textarea {
                    width: 100%;
                    height: 180px;
                    font-family: monospace;
                    font-size: 15px;
                    padding: 10px;
                    border-radius: 6px;
                    border: 1px solid #ccc;
                    box-sizing: border-box;
                    margin-top: 10px;
                }
                .btn {
                    margin-top: 15px;
                    padding: 12px 24px;
                    font-size: 16px;
                    font-weight: 600;
                    color: white;
                    background-color: #666;
                    border: none;
                    border-radius: 6px;
                    cursor: pointer;
                    transition: background-color 0.3s ease;
                }
                .btn:hover {
                    background-color: #333;
                }
                .loader {
                    display: none;
                    font-weight: bold;
                    color: #555;
                    margin-top: 10px;
                }
                .chat-log {
                    background: #ffffff;
                    padding: 25px;
                    border-radius: 10px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                }
                .chat-log p {
                    margin-bottom: 15px;
                }
                .chat-log h2 {
                    margin-top: 0;
                    color: #2c3e50;
                    font-size: 22px;
                }
                .chat-log h3 {
                    margin-top: 30px;
                    font-size: 18px;
                    color: #2c3e50;
                }
                .chat-log audio {
                    margin-top: 10px;
                    width: 100%;
                }
            </style>
            <script>
                function showLoader() {
                    document.getElementById("loader").style.display = "block";
                }
            </script>
        </head>
        <body>
            <div class="container">
                <div class="logo-bar">
                    <img src="{{ url_for('static', filename='aissyst_logo.png') }}" alt="AIsyst Logo">
                </div>
                                    
                <h1>🧠 Sales Coaching Generator</h1>
                <form method="post" onsubmit="showLoader()">
                    <label><b>Paste your sales call summary:</b></label><br>
                    <textarea name="sales_input" required>{{ request.form.get("sales_input", "") }}</textarea><br>
                    <button class="btn" type="submit">Generate Coaching</button>
                    <div id="loader" class="loader">⏳ Generating discussion, please wait...</div>
                </form>

                {% if conversation_log %}
                <div class="chat-log">
                    <h2>🗣️ Team Discussion</h2>
                    {{ conversation_log | safe }}
                    <h3>🔊 Audio Playback</h3>
                    <audio controls>
                        <source src="{{ url_for('static', filename='full_conversation.mp3') }}" type="audio/mpeg">
                        Your browser does not support the audio element.
                    </audio>
                    <h3>💬 Ask Compa a follow-up:</h3>
                    <form method="post">
                        <input type="text" name="followup_input" placeholder="Type your question…" style="width:80%" required>
                        <button class="btn" type="submit">Send</button>
                    </form>
                </div>
                {% endif %}
            </div>
        </body>
        </html>
    ''', 
    conversation_log=conversation_log,
    audio_file_path=audio_file_path)

# Run the Flask app
if __name__ == '__main__':
    # Read the port Render provides (default to 5000 if not set)
    port = int(os.environ.get("PORT", 5000))
    # Listen on all interfaces so Render can route to it
    app.run(host="0.0.0.0", port=port, debug=True)

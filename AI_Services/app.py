# app.py

import torch
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig
)
from datetime import datetime


# MODEL SETTINGS


model_id = "NCAIR1/N-ATLaS"



bnb_config = BitsAndBytesConfig(
    load_in_8bit=True  # just load in 8-bit on GPU
)


# Use the GPU Lightning gives OR fallback to CPU
device = "cuda" if torch.cuda.is_available() else "cpu"


# LOAD TOKENIZER + MODEL

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(model_id)

print("Loading model in 8-bit quantization...")
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=bnb_config,
    device_map="auto",     # Lightning-safe
)

model.eval()
print("Model loaded successfully.")



# LLM INFERENCE FUNCTIONS

def _format_text(messages):
    current_date = datetime.now().strftime('%d %b %Y')
    return tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=False,
        date_string=current_date
    )

# Controlling Escape Sequence
import re

def normalize_llm_output(text: str) -> str:
    text = re.sub(r"\n+", ". ", text)
    text = re.sub(r"\.\s+\.", ".", text)
    return text.strip()


def ask_llm(prompt: str, system_instruction: str):

    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": prompt},
    ]

    text = _format_text(messages)

    inputs = tokenizer(
        text,
        return_tensors="pt",
        add_special_tokens=False
    ).to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=400,
            temperature=0.5,
            repetition_penalty=1.1
        )

    decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)

    # 🔥 HARD CUT: take only text AFTER the prompt
    if prompt in decoded:
        decoded = decoded.split(prompt, 1)[-1]

    return decoded.strip()



# API METHODS

# async def summarize_text(text, lang):
#     prompt = f"""
# You are a Nigerian personal finance assistant.

# The user provided a WEEKLY EXPENSE LOG in free text.

# TASK:
# 1. Extract ALL expense items mentioned
# 2. List each expense clearly in bullet points with amounts in naira (₦)
# 3. Calculate the TOTAL weekly spending
# 4. Give ONE short insight on spending behavior
# 5. Give ONE practical suggestion to reduce spending

# RULES:
# - Use ₦ for all money
# - If an amount is missing, estimate reasonably and state it clearly
# - Be realistic and Nigeria-aware
# - Do NOT invent expenses not mentioned
# - Keep it concise

# OUTPUT FORMAT (STRICT):

# WEEKLY EXPENSE BREAKDOWN:
# • <Item> - ₦<amount>
# • <Item> - ₦<amount>

# TOTAL SPENT THIS WEEK: ₦<total>

# INSIGHT:
# <one short sentence>

# SUGGESTION:
# <one practical tip>

# Explain in {lang}.

# EXPENSE LOG:
# {text}
# """
#     return ask_llm(prompt, "You analyze expenses and give financial insights.")

async def summarize_text(text, lang):
    prompt = f"""
You are a Nigerian personal finance assistant.

The user provided a WEEKLY EXPENSE LOG in free text.

TASK:
1. Extract ALL expense items mentioned
2. List each expense clearly in bullet points with amounts in naira (₦)
3. Calculate the TOTAL weekly spending
4. Give ONE short insight on spending behavior
5. Give ONE practical suggestion to reduce spending

RULES:
- Use ₦ for all money
- If an amount is missing, estimate reasonably and state it clearly
- Be realistic and Nigeria-aware
- Do NOT invent expenses not mentioned
- Keep it concise
-Replace all line breaks with full stops and rewrite as flowing sentences.


OUTPUT FORMAT (STRICT):

WEEKLY EXPENSE BREAKDOWN:
• <Item> - ₦<amount>
• <Item> - ₦<amount>

TOTAL SPENT THIS WEEK: ₦<total>

INSIGHT:
<one short sentence>

SUGGESTION:
<one practical tip>

Explain in {lang}.

EXPENSE LOG:
{text}
"""

    raw_response = ask_llm(
        prompt,
        "You analyze expenses and give financial insights."
    )

    #  HARD CUT: remove echoed system/user text
    clean_response = raw_response.split("assistant")[-1].strip()

    return normalize_llm_output(clean_response)




async def investment_suggestion(lang):
    prompt = f"""
    You are a Nigerian investment expert.

Evaluate ONLY these two platforms:
- Cowrywise - https://cowrywise.com
- Bamboo - https://investbamboo.com
- Risevest - https://risevest.com
- PiggyVest (Invest section) - https://piggyvest.com/invest
- Chaka - https://chaka.com

Select ONLY ONE platform RANDOMLY as the final recommendation for a user investing ₦200,000.  
Output ONLY Two sentences in this exact format:
-You can speak Yoruba, Hausa, Igbo Pidgin and English
-Replace all line breaks with full stops and rewrite as flowing sentences.


"If you invest <amount> (any amount of your choice) in <platform>, in 6 months you will have <estimated return>."
"Click on this link <platform link> to invest."

randomly choose the platforms and the links given to you for each suggestions at a time. 
DO NOT REPEATE AN OPTION AT A TIME
The estimated return should not be in percent. Just the total amount alone.
Do NOT write anything else. No lists, no comparisons, no extra sentences.  
Explain in {lang}.
    """

    response = ask_llm(prompt, "You are a Nigerian investment expert.")  # no await

    # Extract the assistant sentence
    lines = response.split("\n")
    assistant_line = [line for line in lines if line.lower().startswith("if you invest")]
    final_output = assistant_line[0].strip() if assistant_line else ""
    return final_output



# async def investment_suggestion(lang):
#     prompt = f"""
# You are a Nigerian investment expert.

# Evaluate ONLY these platforms:
# - Cowrywise - https://cowrywise.com
# - Bamboo - https://investbamboo.com
# - Risevest - https://risevest.com
# - PiggyVest (Invest section) - https://piggyvest.com/invest
# - Chaka - https://chaka.com

# TASK:
# - Randomly select ONLY ONE platform
# - Assume an investment of ₦200,000
# - Estimate a realistic 6-month return (not percentage)
# - Output EXACTLY two sentences
# - Replace line breaks with full s



# prompt for loan suggestion

async def loan_suggestion(lang: str):
    prompt = f"""
Below are VERIFIED Nigerian loan providers.
Evaluate ONLY these providers and choose ONE final recommendation.

Loan Providers:
1. Carbon - https://getcarbon.co
2. FairMoney - https://fairmoney.ng
3. Renmoney - https://renmoney.com
4. Aella Credit - https://aellaapp.com
5. Branch - https://branch.co/ng

Choose a realistic loan amount between ₦50,000 and ₦500,000
and a repayment duration between 3 and 6 months.

Output EXACTLY TWO sentences in this format:

"If you take a ₦<amount - select randomly> loan from <provider- select randomly> over <months> months, you will pay approximately ₦<total repayment>."
"Click here to apply: <platform link>"

Rules:
- EXACTLY two sentences
- No bullet points
- No extra explanations
- Be conservative and realistic with interest
- This is informational, not financial advice
-You can speak Yoruba, Hausa, Igbo Pidgin and English
-Replace all line breaks with full stops and rewrite as flowing sentences.

Explain in {lang}.
"""

    response = ask_llm(prompt, "You are a Nigerian loan comparison expert.")

    # Keep only the two required lines
    lines = [line.strip() for line in response.split("\n") if line.strip()]

    loan_line = next(
        (l for l in lines if l.lower().startswith("if you take")), ""
    )
    link_line = next(
        (l for l in lines if l.lower().startswith("click")), ""
    )

    return {
        "loan_summary": loan_line,
        "apply_link": link_line
    }




# async def investment_suggestion(lang):
#     system_prompt = "You are a Nigerian investment expert."

#     user_prompt = f"""
# Evaluate ONLY these platforms:
# - Cowrywise - https://cowrywise.com
# - Bamboo - https://investbamboo.com
# - Risevest - https://risevest.com
# - PiggyVest (Invest section) - https://piggyvest.com/invest
# - Chaka - https://chaka.com

# TASK:
# - Randomly select ONLY ONE platform
# - Assume an investment of ₦200,000
# - Estimate a realistic 6-month return (not percentage)
# - Output EXACTLY two sentences
# - Replace line breaks with full stops
# - Do NOT add extra text

# FORMAT (STRICT):
# If you invest <amount> in <platform>, in 6 months you will have <estimated return>. Click on this link <platform link> to invest.

# Explain in {lang}.
# """

#     messages = [
#         {"role": "system", "content": system_prompt},
#         {"role": "user", "content": user_prompt}
#     ]

#     response = ask_llm(messages)

#     return response.strip()







async def side_hustle_recommendation(skills: str, lang: str):
    prompt = f"""
User skills (raw text): {skills}
Urgency: Needs income within 1-7 days

You must first IDENTIFY specific, practical abilities from the skills text.
Then map each ability to a REAL, CONCRETE side hustle title.

Respond STRICTLY in this language: {lang}

VERIFIED Nigerian platforms (use ONLY these):
1. Upwork - https://www.upwork.com
2. Fiverr - https://www.fiverr.com
3. Toptal - https://www.toptal.com
4. Jiji Services - https://jiji.ng/services
5. Indeed Nigeria - https://ng.indeed.com
6. Facebook Marketplace - https://www.facebook.com/marketplace
7. WhatsApp Business - https://www.whatsapp.com/business

TASK:
- Suggest EXACTLY three fast-paying side hustles
- EACH hustle name must be specific and skill-based
- EACH must be something a Nigerian can start within 7 days
- EACH must include ONE platform link

VERY IMPORTANT RULES:
- Do NOT use generic names like:
  "freelance service", "remote gig", "local service", "online work"
- Hustle names must look like real jobs (e.g. “Logo Designer”, “Phone Repair Technician”)
- EXACTLY three lines
- No explanations
- No numbering
- No extra text
-You can speak Yoruba, Hausa, Igbo Pidgin and English
-Replace all line breaks with full stops and rewrite as flowing sentences.

OUTPUT FORMAT (STRICT):
YOU CAN APPLY FOR A <VERY SPECIFIC SIDE HUSTLE NAME> SIDE HUSTLE ON <PLATFORM LINK - select from the provided options randomly>
"""

    response = ask_llm(prompt, "You are a Nigerian job and hustle expert.")

    lines = [line.strip() for line in response.split("\n") if line.strip()]

    hustle_lines = [
        line for line in lines
        if line.upper().startswith("YOU CAN APPLY") and "HTTP" in line.upper()
    ]

    # Strong fallback (still skill-aware)
    if not hustle_lines:
        return [
            f"You can apply for a {skills.strip()}-related service side hustle on https://www.fiverr.com",
            f"You can apply for a {skills.strip().upper()} contract side hustle on https://www.upwork.com",
            f"You can apply for a local {skills.strip().upper()} service side hustle on  https://jiji.ng/services",
        ]

    return hustle_lines[:3]





async def weekly_expense_report(expenses: dict, income: int, lang: str):
    expense_lines = "\n".join(
        [f"- {k}: ₦{v}" for k, v in expenses.items()]
    )

    prompt = f"""
User weekly income: ₦{income}

User weekly expenses (category : amount):
{expense_lines}

Analyze the user's weekly spending behavior and financial health internally.

Then output ONLY ONE sentence in this exact format:

"My weekly money action: <clear practical action the user should take this week>."

Rules:
- ONE sentence only
- No analysis, no breakdown, no explanations
- Practical and realistic for Nigeria
- Friendly and supportive tone
- This is informational, not financial advice
-You can speak Yoruba, Hausa, Igbo Pidgin and English
-Replace all line breaks with full stops and rewrite as flowing sentences.

Explain in {lang}.
"""

    response = ask_llm(
        prompt,
        "You are a seasoned Nigerian financial advisor focused on practical money wisdom."
    )

    # Extract only the action sentence
    lines = response.split("\n")
    action_line = [
        line.strip()
        for line in lines
        if line.lower().startswith("my weekly money action")
    ]

    return normalize_llm_output(action_line[0]) if action_line else ""






# CHAT_MEMORY = {}

# async def financial_chatbot(user_id: str, message: str, lang: str):

#     if user_id not in CHAT_MEMORY:
#         CHAT_MEMORY[user_id] = []

#     # Keep only last 6 messages
#     CHAT_MEMORY[user_id] = CHAT_MEMORY[user_id][-6:]

#     # System prompt
#     system_prompt = f"""
# You are KudiPAL, a smart Nigerian financial assistant.

# Rules:
# - Be practical and Nigeria-aware
# - Use naira (₦)
# - Avoid hype or guarantees
# - Be concise and helpful
# - Speak strictly in {lang}
# - IMPORTANT: Only respond to the user query. Do NOT repeat the rules, system prompt, or persona.
# """

#     # Build conversation history
#     conversation = ""
#     for msg in CHAT_MEMORY[user_id]:
#         conversation += f"{msg['role']}: {msg['content']}\n"

#     # User prompt
#     prompt = f"""
# Conversation so far:
# {conversation}

# User: {message}

# Respond clearly and helpfully, ONLY providing the assistant's reply.
# """

#     # Get LLM response
#     response = ask_llm(prompt, system_prompt)

#     # Update memory
#     CHAT_MEMORY[user_id].append({"role": "user", "content": message})
#     CHAT_MEMORY[user_id].append({"role": "assistant", "content": response})

#     return response

#AI ASSISTANT SERVICE

# 


CHAT_MEMORY = {}

async def financial_chatbot(user_id: str, message: str, lang: str):

    if user_id not in CHAT_MEMORY:
        CHAT_MEMORY[user_id] = []

    # Keep only last 6 messages
    CHAT_MEMORY[user_id] = CHAT_MEMORY[user_id][-6:]

    system_prompt = f"""
You are KudiPAL, a smart Nigerian financial assistant.

Rules:
- Be practical and Nigeria-aware
- Use naira (₦)
- Avoid hype or guarantees
- Be concise and helpful
- Speak strictly in {lang}
- IMPORTANT: Respond ONLY with the final answer to the user.
-Replace all line breaks with full stops and rewrite as flowing sentences.
"""

    conversation = ""
    for msg in CHAT_MEMORY[user_id]:
        conversation += f"{msg['role'].upper()}: {msg['content']}\n"

    prompt = f"""
Conversation so far:
{conversation}

USER: {message}
"""

    raw_response = ask_llm(prompt, system_prompt)

    #  HARD FILTER — extract only assistant reply
    response = raw_response.split("assistant")[-1].strip()

    CHAT_MEMORY[user_id].append({"role": "user", "content": message})
    CHAT_MEMORY[user_id].append({"role": "assistant", "content": response})

    return normalize_llm_output(response)




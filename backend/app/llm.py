"""The OpenAI model every step uses, its price, and how to call it.

gpt-4o-mini and gpt-4.1-mini shut down on 2027-01-14; gpt-6-luna is the replacement OpenAI names.
"""

MODEL = "gpt-6-luna"

# USD per 1M tokens, standard tier (developers.openai.com/api/docs/pricing, read 2026-12-23)
PRICE_INPUT = 0.10
PRICE_OUTPUT = 0.50

# Added to every chat call. Luna reasons at "medium" unless told not to, and reasoning tokens
# are billed as output and count against max_completion_tokens.
CHAT_PARAMS = {"reasoning_effort": "none"}

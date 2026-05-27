# worker/llm_pipeline.py
import os
import json
import pathway as pw
from pathway.xpacks import llm as pw_llm

# env: make sure PATHWAY_LICENSE_KEY is set in the shell you run this script
# e.g. export PATHWAY_LICENSE_KEY="..." before running

# 1) create an LLM wrapper (OpenAI example)
# provide api_key via OPENAI_API_KEY env OR pass api_key="..."
model = pw_llm.llms.OpenAIChat(api_key=os.getenv("OPENAI_API_KEY"), model=os.getenv("OPENAI_MODEL", "gpt-4"))

# 2) build a tiny in-memory dataset with the prompt(s)
prompts = pw.new_table([
    {"tx_id": "TXN_E683F283A3D3453B",
     "prompt": "Return JSON: {\"hello\":\"world\"}"}
])

# 3) generate results using the helper that converts prompts into the provider call
# prompt_chat_single_qa is a helper available in the xpack to turn QA-like prompts into model calls
responses = prompts.select(
    pw.this.tx_id,
    result=model(pw_llm.llms.prompt_chat_single_qa(pw.this.prompt))
)

# 4) print results when pipeline runs
def writer(df):
    # df is a pandas-like result produced by the writer
    print("RESPONSES:", df)

# 5) run the pipeline and output the results
pw.run(writer, responses)

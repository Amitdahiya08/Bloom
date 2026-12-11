## The story

You have notes everywhere: SQL tricks from Glow Closet, the booking race from Bloom Salon, resume bullets you rewrote three times. Now you get **Muse**, a study and career assistant that knows your notes, remembers what you talked about, keeps your study list, and answers with citations to what you actually wrote.

Muse is an **AI agent harness**: the code around a language model that turns it into a product. That code chooses the model, builds the prompt, gives the model tools and runs them, looks things up in your notes, blocks bad input, checks the output, and records every run. Companies building with AI hire engineers to write exactly this layer, and "tell me about something you built with LLMs" is now a standard interview question. This is the project interviewers will ask you about first.

You build it with **LangChain**, the most widely used Python library for LLM applications, and with real **open-source models** that run free on your own laptop through **Ollama**. Every check runs on LangChain's fake models instead: offline, instant, the same every time. That swap is Dependency Inversion from Moodboard, used for real. ✿

## What you will build

An AI assistant API at `/api/muse/`, in Django REST Framework:

- **One interface, any model**: a provider layer that hands out a LangChain chat model, a fake one by default or OpenChat running in Ollama.
- **Memory**: conversations and messages in the database, turned into prompts with `ChatPromptTemplate`.
- **Tools and an agent loop**: the model asks to add a study task, your loop runs the tool, feeds the result back, and stops after a step limit.
- **RAG**: your notes chunked, embedded and stored in a vector store, the closest chunks put into the prompt, and citations in the answer.
- **Guardrails**: prompt-injection blocking, personal data redacted, and a study plan returned as JSON that must match a schema.
- **Tracing and evals**: every run recorded with its steps, tokens and latency, and an eval command that prints a scorecard.

## What you will be able to do

- Explain tokens, context windows, temperature, embeddings and hallucination precisely, in an interview
- Swap one model for another (open-source, hosted or fake) without touching business logic
- Write the agent loop behind "AI agents" yourself, and explain agents vs chains
- Build RAG over real documents and say when to choose RAG over fine-tuning
- Defend an AI feature against prompt injection and malformed output
- Prove an AI feature works with evals, and debug it with traces

from uuid import uuid4
from langchain_core.messages import HumanMessage
from src.agent.graph import graph

def main() -> None:
    thread_id = input("Thread ID (press enter to generate a new one): ").strip() or str(uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    print(f"Using thread_id={thread_id}")
    print("Type 'salir', 'exit', or 'quit' to end session.\n")

    while True:
        text = input("You: ").strip()
        if text.lower() in {"salir", "exit", "quit"}:
            print("Session ended.")
            break
        if not text:
            continue

        result = graph.invoke(
            {"messages": [HumanMessage(content=text)]},
            config=config,
        )
        print(f"Assistant: {result['messages'][-1].content}\n")

if __name__ == "__main__":
    main()

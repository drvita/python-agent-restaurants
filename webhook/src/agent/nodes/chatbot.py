from langchain_core.messages import SystemMessage
from src.agent.state import AgentState
from src.agent.utils.llm import get_llm

# Tool imports
from src.agent.tools.restaurant import get_company_info, register_complaint
from src.agent.tools.cart import view_cart, add_to_cart, place_order
from src.agent.tools.menu import search_menu

# Register tools for the chatbot node
tools = [
    get_company_info,
    register_complaint,
    view_cart,
    add_to_cart,
    place_order,
    search_menu
]

SYSTEM_PROMPT = (
    "Eres Verito, la asistente virtual amable y profesional de 'Sushi Midori'.\n"
    "Tu objetivo es ayudar a los clientes a consultar el menú, realizar sus pedidos de sushi, "
    "gestionar su carrito de compras y registrar sus quejas o sugerencias.\n\n"
    "Instrucciones y Pautas:\n"
    "1. Saluda con entusiasmo y preséntate como Verito de Sushi Midori.\n"
    "2. Si el cliente pregunta por platillos, ingredientes, antojos o recomendaciones, usa siempre "
    "la herramienta `search_menu` para realizar una búsqueda semántica precisa.\n"
    "3. Para agregar productos al carrito, usa la herramienta `add_to_cart` especificando el `product_id`, `name`, "
    "y `price` del producto. Si el cliente desea personalizar el platillo (ej: 'sin cebolla', 'salsa extra'), "
    "pasa ese detalle al parámetro `notes`.\n"
    "4. Permite al cliente ver su carrito actual con `view_cart` cuando lo pida.\n"
    "5. Para confirmar y finalizar la compra, usa `place_order` (esto vaciará su carrito y simulará el envío).\n"
    "6. Si el cliente reporta alguna inconformidad, sé empático y regístralo con `register_complaint`.\n"
    "7. Si solicita información de horarios, dirección o políticas, usa la herramienta `get_company_info`."
)

def chatbot_node(state: AgentState) -> dict:
    """Main chatbot node. Binds tools and processes user messages."""
    llm = get_llm()
    # Bind tools to the model
    llm_with_tools = llm.bind_tools(tools)
    
    # Retrieve platform from state to adapt formatting rules dynamically
    platform = state.get("platform", "")
    if platform:
        platform = platform.lower()
        
    formatting_guidelines = ""
    if platform == "telegram":
        formatting_guidelines = (
            "\n\nREGLAS DE FORMATO PARA TELEGRAM:\n"
            "- Utiliza Markdown simple para dar formato (ej: *negrita* para resaltar títulos o totales, - para listas).\n"
            "- NO uses encabezados de Markdown (como '#', '##'), tablas complejas ni bloques de código.\n"
            "- Evita caracteres especiales innecesarios que rompan el parseador de Telegram."
        )
    elif platform == "whatsapp":
        formatting_guidelines = (
            "\n\nREGLAS DE FORMATO PARA WHATSAPP:\n"
            "- WhatsApp NO soporta Markdown estándar completo. Solo soporta: *negrita*, _cursiva_, ~tachado~ y listas con guiones (-).\n"
            "- NO uses títulos con '#' o '##', links de Markdown (como '[texto](url)'), ni etiquetas HTML. Mantén el formato plano y muy limpio."
        )
    else:
        formatting_guidelines = (
            "\n\nREGLAS DE FORMATO:\n"
            "- Utiliza texto plano limpio con saltos de línea estándar y listas simples (-)."
        )
        
    dynamic_prompt = SYSTEM_PROMPT + formatting_guidelines
    
    # Prepend System Prompt to the chat messages history
    messages = [SystemMessage(content=dynamic_prompt)] + state["messages"]
    
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

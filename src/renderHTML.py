from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

def json_to_html(cv_data: dict, template_dir: str, template_name: str, output_html: Path) -> None:
    """
    Toma los datos del CV en diccionario y los inyecta en una plantilla Jinja2.
    """
    # Configuramos el entorno de Jinja para que busque en tu carpeta
    env = Environment(
        loader=FileSystemLoader(template_dir),
        autoescape=select_autoescape(enabled_extensions=("html", "htm", "xml"), default=True),
    )
    template = env.get_template(template_name)

    # Renderizamos pasando el diccionario
    html_content = template.render(cv_data)

    # Guardamos el resultado en un archivo temporal
    with open(output_html, 'w', encoding='utf-8') as f:
        f.write(html_content)
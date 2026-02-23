from nicegui import ui
import asyncio
from dotenv import load_dotenv
import os
import sys

# Ensure current directory is in the import path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ebook_generator import EbookConfig, EbookGenerator

load_dotenv()
default_key = os.getenv("GOOGLE_API_KEY", "")

@ui.page('/')
def index():
    # Estilos globais e tema dark premium
    ui.query('body').style('background-color: #0d1117; color: #c9d1d9;')
    
    with ui.column().classes('w-full max-w-4xl mx-auto items-center p-8'):
        ui.label('📚 Ebook Generator Pro').classes('text-5xl font-extrabold mb-2 bg-clip-text text-transparent bg-gradient-to-r from-teal-400 to-indigo-500')
        ui.label('A primeira fábrica de livros gerada do zero por Agentes de IA.').classes('text-xl opacity-70 mb-10')
        
        with ui.card().classes('w-full p-8 rounded-2xl shadow-2xl bg-[#161b22] border border-gray-800'):
            with ui.row().classes('w-full gap-6'):
                api_key = ui.input('Google Gemini API Key', password=True, value=default_key).classes('flex-1')
                topic = ui.input('Qual o tema do seu Ebook?', placeholder='Ex: A Revolução da IA no Direito').classes('flex-2 w-full text-lg font-bold')
            
            with ui.row().classes('w-full gap-6 mt-6'):
                num_chapters = ui.number('Quantidade de Capítulos', value=5, min=1, max=50, format='%d').classes('flex-1')
                language = ui.select(['Português', 'Inglês', 'Espanhol'], value='Português', label='Idioma').classes('flex-1')
                tone = ui.select(['Profissional', 'Descontraído', 'Criativo', 'Acadêmico', 'Inspirador'], value='Profissional', label='Tom de Voz').classes('flex-1')

            log_container = ui.log().classes('w-full h-64 mt-8 bg-black text-green-400 font-mono text-sm p-4 rounded-xl border border-gray-800 shadow-inner')

            async def start_generation():
                if not api_key.value or not topic.value:
                    ui.notify('Por favor, preencha a API Key e o Tema.', type='warning', position='top-right')
                    return
                
                config = EbookConfig(
                    api_key=api_key.value,
                    topic=topic.value,
                    num_chapters=int(num_chapters.value),
                    language=language.value,
                    tone=tone.value,
                    output_filename="meu_ebook_premium.pdf"
                )
                
                btn.disable()
                log_container.clear()

                def append_log(msg: str):
                    log_container.push(msg)

                ui.notify('Iniciando produção. Sente-se e aguarde a mágica!', type='info', position='top-right')
                generator = EbookGenerator(config, status_callback=append_log)
                try:
                    await generator.create_ebook()
                    ui.notify('Seu Ebook está pronto! Verifique a pasta.', type='positive', position='top-right', timeout=10000)
                except Exception as e:
                    ui.notify(f'Oops, ocorreu um erro: {e}', type='negative', position='top-right')
                    log_container.push(f"❌ FATAL ERROR: {str(e)}")
                finally:
                    await generator.close()
                    btn.enable()

            btn = ui.button(
                '🎨 GERAR EBOOK PREMIUM', 
                on_click=start_generation
            ).classes('w-full mt-10 h-16 text-xl tracking-wider font-bold rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 transition-all shadow-lg text-white')

ui.run(title='Ebook Generator Pro', port=8080, dark=True)

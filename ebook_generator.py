
import os
import io
import asyncio
import logging
import random
import re
from typing import List, Optional, Callable, Awaitable, Union
from urllib.parse import quote

import google.generativeai as genai
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from dotenv import load_dotenv
from PIL import Image
import httpx
from pydantic import BaseModel, Field
import markdown
from ebooklib import epub

# Configuration & Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("EbookGenerator")

# Load environment variables
load_dotenv()

# Data Models
class EbookConfig(BaseModel):
    api_key: str = Field(..., description="Google API Key")
    topic: str = Field(..., description="Main topic of the ebook")
    num_chapters: int = Field(default=5, ge=1, le=50, description="Number of chapters")
    target_model: str = Field(default="gemini-2.5-flash", description="Gemini text model to use")
    output_filename: str = Field(default="ebook.pdf", description="Output PDF filename")
    language: str = Field(default="Português", description="Language of the ebook")
    tone: str = Field(default="Profissional", description="Tone of writing")

class PDF(FPDF):
    def __init__(self) -> None:
        super().__init__()
        self.set_margins(left=25, top=25, right=25)
        self.set_auto_page_break(auto=True, margin=25)
        # Load Windows fonts for Unicode support
        try:
            self.add_font("Arial", "", r"C:\Windows\Fonts\arial.ttf")
            self.add_font("Arial", "B", r"C:\Windows\Fonts\arialbd.ttf")
            self.add_font("Arial", "I", r"C:\Windows\Fonts\ariali.ttf")
            self.font_family_name = "Arial"
        except Exception as e:
            logger.warning(f"Could not load Arial font ({e}). Using Helvetica.")
            self.font_family_name = "Helvetica"

    def header(self) -> None:
        self.set_text_color(150, 150, 150)
        self.set_font(self.font_family_name, 'B', 10)
        self.cell(0, 10, 'Ebook Premium Output', new_x=XPos.RIGHT, new_y=YPos.TOP, align='C')
        self.ln(15)

    def footer(self) -> None:
        self.set_y(-20)
        self.set_text_color(150, 150, 150)
        self.set_font(self.font_family_name, 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', new_x=XPos.RIGHT, new_y=YPos.TOP, align='C')

    def chapter_title(self, title: str) -> None:
        self.add_page()
        self.set_text_color(33, 37, 41)
        self.set_font(self.font_family_name, 'B', 24)
        self.cell(0, 15, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='L')
        self.ln(8)

    def chapter_body(self, body: str) -> None:
        self.set_text_color(51, 51, 51)
        self.set_font(self.font_family_name, '', 12)
        try:
            # HTML generation via Markdown, FPDF handles basic HTML tags (h1-h6, b, i, ul, li).
            html_content = markdown.markdown(body, extensions=['extra', 'sane_lists'])
            self.write_html(html_content)
        except Exception as e:
            logger.warning(f"write_html failed ({e}), falling back to text.")
            clean_body = body.replace('**', '').replace('##', '').replace('#', '') 
            self.multi_cell(0, 8, clean_body)
        self.ln()

    def add_toc(self, chapters: List[str]) -> None:
        self.add_page()
        self.set_font(self.font_family_name, 'B', 20)
        self.cell(0, 15, "Sumário", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        self.ln(10)
        self.set_font(self.font_family_name, '', 14)
        for i, chapter in enumerate(chapters):
            self.cell(0, 10, f"{i+1}. {chapter}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def add_image(self, image_data: bytes) -> None:
        try:
            img = Image.open(io.BytesIO(image_data))
            if img.mode in ("RGBA", "P"): 
                img = img.convert("RGB")
                
            width, height = img.size
            max_width = 190
            ratio = max_width / width
            new_height = height * ratio
            
            temp_img_path = f"temp_img_{random.randint(0, 10000)}.jpg"
            img.save(temp_img_path)
            
            self.image(temp_img_path, x=10, w=max_width)
            self.ln(new_height + 5)
            
            if os.path.exists(temp_img_path):
                os.remove(temp_img_path)
                
        except Exception as e:
            logger.error(f"Error adding image to PDF: {e}")

class EbookGenerator:
    def __init__(self, config: EbookConfig, status_callback: Optional[Callable[[str], Union[None, Awaitable[None]]]] = None) -> None:
        self.config = config
        self.status_callback = status_callback
        genai.configure(api_key=self.config.api_key)
        self.model = genai.GenerativeModel(self.config.target_model)
        self.http_client = httpx.AsyncClient(timeout=45.0)

    async def log_status(self, msg: str) -> None:
        logger.info(msg)
        if self.status_callback:
            if asyncio.iscoroutinefunction(self.status_callback):
                await self.status_callback(msg)
            else:
                self.status_callback(msg)

    async def close(self) -> None:
        await self.http_client.aclose()

    async def generate_content_with_retry(self, prompt: str, retries: int = 5) -> str:
        for attempt in range(retries):
            try:
                response = await self.model.generate_content_async(prompt)
                return response.text
            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str or "quota" in error_str:
                    wait_time = (2 ** attempt) + random.uniform(0, 1) + 20 
                    await self.log_status(f"⚠️ Limite de API. Aguardando {wait_time:.1f}s ({attempt+1}/{retries})...")
                    await asyncio.sleep(wait_time)
                elif "404" in error_str or "not found" in error_str:
                    await self.log_status(f"⚠️ Modelo {self.config.target_model} não encontrado, fallback...")
                    self.config.target_model = "gemini-1.5-flash"
                    self.model = genai.GenerativeModel(self.config.target_model)
                    continue
                else:
                    await self.log_status(f"❌ Erro de geração: {e}")
                    return f"(Erro na geração: {e})"
        return "(Falha após várias tentativas)"

    async def generate_image(self, prompt: str) -> Optional[bytes]:
        try:
            await self.log_status("🎨 Gerando imagem via Pollinations.ai...")
            safe_prompt = quote(prompt)
            url = f"https://image.pollinations.ai/prompt/{safe_prompt}?nologo=true&enhance=true&width=1280&height=720"
            
            response = await self.http_client.get(url, follow_redirects=True)
            response.raise_for_status()
            await self.log_status("✅ Imagem gerada com sucesso!")
            return response.content
        except httpx.HTTPError as e:
            await self.log_status(f"❌ HTTP Error Pollinations: {e}")
        except Exception as e:
            await self.log_status(f"❌ Erro inesperado imagem: {e}")
        return None

    async def create_ebook(self) -> None:
        await self.log_status(f"🚀 Iniciando Ebook: '{self.config.topic}' ({self.config.num_chapters} capítulos)")
        pdf = PDF()
        
        # Init EPUB
        book_epub = epub.EpubBook()
        book_epub.set_identifier(f"id{random.randint(10000, 99999)}")
        book_epub.set_title(self.config.topic)
        book_epub.set_language(self.config.language[:2].lower())

        # 1. Generate Outline
        await self.log_status("📝 Gerando Estrutura (Sumário)...")
        outline_prompt = (
            f"Como um experiente autor de best-sellers, crie um sumário sobre '{self.config.topic}' "
            f"contendo exatamente {self.config.num_chapters} capítulos.\n"
            f"Idioma: {self.config.language}.\n"
            f"Siga um tom {self.config.tone}.\n"
            f"Liste APENAS os títulos dos capítulos, um por linha. Não use marcações ou números ou asteriscos."
        )
        outline_text = await self.generate_content_with_retry(outline_prompt)
        
        raw_chapters = [line.strip() for line in outline_text.split('\n') if line.strip()]
        chapters = []
        for c in raw_chapters:
            clean = re.sub(r'^[\d\.\-\*]*\s*', '', c).strip()
            if clean and len(clean) > 3:
                chapters.append(clean)
        chapters = chapters[:self.config.num_chapters]
        
        if not chapters:
            await self.log_status("⚠️ Falha na estrutura. Usando padrão.")
            chapters = [f"Capítulo {i+1}" for i in range(self.config.num_chapters)]
        await self.log_status(f"✅ Estrutura de {len(chapters)} capítulos pronta.")

        # 2. Cover
        pdf.add_page()
        pdf.set_font(pdf.font_family_name, 'B', 30)
        pdf.cell(0, 60, self.config.topic.upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
        
        cover_prompt = f"Professional ebook cover for '{self.config.topic}', minimalist typography style, highly detailed and cinematic."
        cover_img_data = await self.generate_image(cover_prompt)
        if cover_img_data:
            pdf.add_image(cover_img_data)
            book_epub.set_cover("cover.jpg", cover_img_data)
            
        pdf.add_toc(chapters)
        epub_chapters = []

        # 3. Preface
        await self.log_status("🖋️ Escrevendo Prefácio...")
        preface_prompt = (
            f"Escreva um prefácio instigante para o livro '{self.config.topic}'.\n"
            f"Idioma: {self.config.language}. Tom: {self.config.tone}.\n"
            f"Motive o leitor e faça a introdução completa. Use marcações Markdown."
        )
        preface_text = await self.generate_content_with_retry(preface_prompt)
        
        pdf.chapter_title("Prefácio")
        pdf.chapter_body(preface_text)
        
        c_pref = epub.EpubHtml(title="Prefácio", file_name="preface.xhtml", lang=self.config.language[:2].lower())
        c_pref.content = f'<h1>Prefácio</h1>' + markdown.markdown(preface_text, extensions=['extra', 'sane_lists'])
        book_epub.add_item(c_pref)
        epub_chapters.append(c_pref)

        # 4. Chapters
        for i, chapter_title in enumerate(chapters):
            await self.log_status(f"✍️ Elaborando Capítulo {i+1}/{len(chapters)} (Rascunho): {chapter_title}")
            
            # Draft phase
            draft_prompt = (
                f"Você é um especialista. Escreva detalhadamente o capítulo intitulado '{chapter_title}' para o livro '{self.config.topic}'.\n"
                f"Idioma: {self.config.language}. Tom: {self.config.tone}.\n"
                f"Apresente exemplos enriquecedores, dados factuais e muita profundidade. Seja extenso.\n"
                f"Siga rigorosamente as diretrizes formatação de 'Design Editorial Digital Premium':\n"
                f"- Hierarquia Visual (Typographic Hierarchy): Use H2 (##) para seções principais e H3 (###) para subdivisões.\n"
                f"- Callouts (Blocos de Destaque): Sempre inclua citações (usando blockquote com '>') para insights fundamentais, dados cruciais ou frases de efeito.\n"
                f"- Grid System / Organização: Utilize pelo menos uma Tabela Markdown para apresentar resumidamente comparativos ou metodologias.\n"
                f"- Listas Estruturadas: Use listas com marcadores ou numeradas para passo-a-passo detalhados.\n"
                f"O objetivo é um Layout Premium de Alta Conversão, parecendo um produto caro super estruturado e hiper-escaneável."
            )
            draft_content = await self.generate_content_with_retry(draft_prompt)
            
            # Reviewer agent phase
            await self.log_status(f"🧐 Agente Revisor analisando o Capítulo {i+1}...")
            review_prompt = (
                f"Atue como um rigoroso Editor-Chefe experiente em infoprodutos de alto valor.\n"
                f"Revise e eleve o nível deste rascunho do livro '{self.config.topic}'.\n"
                f"Remova redundâncias e texto repetitivo. Garanta que o estilo '{self.config.tone}' seja impecável e persuasivo.\n"
                f"MANTENHA E ENRIQUEÇA a formatação Markdown (H2, H3, Blockquotes '>', Tabelas de comparativos e Listas).\n"
                f"Se faltam Blockquotes ou Tabelas que facilitariam a leitura dinâmica (scaneabilidade), adicione-os nos pontos mais pertinentes.\n"
                f"A resposta deve ser APENAS o conteúdo final lapidado pronto para o leitor em formatação Markdown Premium.\n\n### RASCUNHO:\n"
                f"{draft_content}"
            )
            final_content = await self.generate_content_with_retry(review_prompt)
            
            # Image Generation
            img_prompt = f"Conceptual subtle minimal art piece for chapter '{chapter_title}' from book '{self.config.topic}'"
            img_data = await self.generate_image(img_prompt)
            
            # Adding to PDF
            pdf.chapter_title(chapter_title)
            if img_data:
                pdf.add_image(img_data)
            pdf.chapter_body(final_content)
            
            # Adding to EPUB
            c = epub.EpubHtml(title=chapter_title, file_name=f'chap_{i}.xhtml', lang=self.config.language[:2].lower())
            html_img = ""
            if img_data:
                img_name = f"chap_img_{i}.jpg"
                img_item = epub.EpubItem(uid=f"image_{i}", file_name=img_name, media_type="image/jpeg", content=img_data)
                book_epub.add_item(img_item)
                html_img = f'<div style="text-align: center;"><img src="{img_name}" style="max-width: 100%; border-radius: 8px;" alt="{chapter_title}"/></div><br/>'
                
            c.content = html_img + f'<h1>{chapter_title}</h1>' + markdown.markdown(final_content, extensions=['extra', 'sane_lists'])
            book_epub.add_item(c)
            epub_chapters.append(c)
            
            await self.log_status(f"✅ Capítulo {i+1} finalizado.")
            await asyncio.sleep(2)

        # 5. Save Outputs
        await self.log_status("💾 Exportando arquivos PDF e EPUB...")
        
        # PDF
        try:
            pdf.output(self.config.output_filename)
        except Exception as e:
            await self.log_status(f"❌ Erro ao salvar PDF: {e}")
            
        # EPUB
        book_epub.toc = tuple(epub_chapters)
        book_epub.add_item(epub.EpubNcx())
        book_epub.add_item(epub.EpubNav())
        
        style = (
            "BODY { font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; line-height: 1.8; padding: 5%; color: #333333; background-color: #ffffff; }\n"
            "h1 { color: #111111; font-size: 2.5em; font-weight: 800; border-bottom: 2px solid #eaeaea; padding-bottom: 10px; margin-bottom: 20px; }\n"
            "h2 { color: #222222; font-size: 1.8em; font-weight: 700; margin-top: 1.5em; margin-bottom: 0.8em; }\n"
            "h3 { color: #444444; font-size: 1.4em; font-weight: 600; margin-top: 1.2em; }\n"
            "p { margin-bottom: 1.2em; }\n"
            "blockquote { border-left: 5px solid #0056b3; background-color: #f8f9fa; padding: 15px 25px; margin: 25px 0; font-style: italic; color: #555555; border-radius: 0 8px 8px 0; font-size: 1.1em; }\n"
            "table { width: 100%; border-collapse: collapse; margin: 25px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }\n"
            "th, td { border: 1px solid #dee2e6; padding: 14px; text-align: left; }\n"
            "th { background-color: #f1f3f5; font-weight: 700; color: #333; }\n"
            "tr:nth-child(even) { background-color: #fdfdfd; }\n"
            "img { border-radius: 12px; max-width: 100%; box-shadow: 0 6px 15px rgba(0,0,0,0.1); margin: 25px 0; }\n"
            "ul, ol { margin-bottom: 20px; padding-left: 25px; }\n"
            "li { margin-bottom: 10px; }\n"
            "strong { color: #1a1a1a; }"
        )
        nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style)
        book_epub.add_item(nav_css)
        book_epub.spine = ['nav', c_pref, *epub_chapters]
        
        epub_filename = self.config.output_filename.replace('.pdf', '.epub')
        try:
            epub.write_epub(epub_filename, book_epub, {})
        except Exception as e:
            await self.log_status(f"❌ Erro ao salvar EPUB: {e}")
            
        await self.log_status(f"🎉 SUCESSO! Ebook gerado:\n📄 {self.config.output_filename}\n📚 {epub_filename}")


async def main() -> None:
    api_key_env = os.getenv("GOOGLE_API_KEY", "")
    if not api_key_env:
        api_key_env = input("Enter your Google API Key: ").strip()
        if not api_key_env:
            logger.error("API Key is required.")
            return

    topic = input("Digite o tema do ebook: ")
    if not topic:
        topic = "Desenvolvimento de Software Moderno"
        
    try:
        num_chapters_str = input("Quantos capítulos você deseja? (Padrão: 5): ")
        num_chapters = int(num_chapters_str) if num_chapters_str.strip() else 5
    except ValueError:
        num_chapters = 5
        
    config = EbookConfig(
        api_key=api_key_env,
        topic=topic,
        num_chapters=num_chapters,
        output_filename="ebook.pdf",
        language="Português",
        tone="Profissional"
    )

    async def print_status(msg: str):
        print(msg)

    generator = EbookGenerator(config, status_callback=print_status)
    try:
        await generator.create_ebook()
    finally:
        await generator.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Process interrupted by user.")

# 📚 Ebook Generator Pro

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Gemini API](https://img.shields.io/badge/Gemini-2.5--Flash-orange.svg)](https://aistudio.google.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

O **Ebook Generator Pro** é uma solução completa e automatizada para criação de livros digitais de alta qualidade. Utilizando os modelos mais avançados do Google Gemini e o poder da geração de imagens via IA, este projeto transforma um simples tema em um ebook estruturado, revisado e pronto para distribuição em formatos PDF e EPUB.

---

## ✨ Funcionalidades Principais

- 🤖 **IA Generativa de Ponta**: Conteúdo gerado pelo `gemini-2.5-flash` para velocidade e profundidade.
- 🎨 **Capa e Ilustrações Automáticas**: Geração de imagens contextuais para cada capítulo via Pollinations.ai.
- 🧐 **Agente Revisor (Editor-Chefe)**: Um processo de revisão automática que melhora a coesão, gramática e formatação do texto.
- 📚 **Multi-Formato**: Exportação simultânea para **PDF** (layout premium) e **EPUB** (reflowable para e-readers).
- 🖼️ **Design Editorial Premium**: Suporte a tabelas, citações (*blockquotes*), listas e hierarquia visual avançada.
- 🌍 **Internacionalização**: Gere conteúdo em **Português, Inglês ou Espanhol**.
- 🎭 **Tom de Voz Personalizável**: Escolha entre tons Profissional, Criativo, Acadêmico, Inspirador ou Descontraído.
- 🖥️ **Interface Moderna**: UI web elegante construída com **NiceGUI**.

---

## 🚀 Como Começar

### Pré-requisitos

- **Python 3.10+**
- Uma chave de API do **Google Gemini** ([Obtenha aqui gratuitamente](https://aistudio.google.com/app/apikey))

### Instalação

1. Clone o repositório ou baixe os arquivos.
2. Navegue até a pasta do projeto:
   ```bash
   cd "gerador de ebook"
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

### Configuração

Crie um arquivo `.env` na raiz do projeto e adicione sua chave:
```env
GOOGLE_API_KEY=sua_chave_aqui
```

---

## 🕹️ Como Usar

### Opção 1: Interface Web (Recomendado)
A maneira mais fácil e visual de gerar seu ebook.
```bash
python gui.py
```
Acesse `http://localhost:8080` no seu navegador. Preencha os detalhes e clique em **GERAR EBOOK PREMIUM**.

### Opção 2: Linha de Comando (CLI)
Para uma geração rápida via terminal.
```bash
python ebook_generator.py
```

---

## 🛠️ Tecnologias Utilizadas

- **[Google Generative AI](https://github.com/google/generative-ai-python)**: Motor de inteligência artificial.
- **[NiceGUI](https://nicegui.io/)**: Interface de usuário web reativa.
- **[fpdf2](https://py-pdf.github.io/fpdf2/)**: Geração de PDFs com suporte a Unicode e HTML.
- **[EbookLib](https://github.com/aerkalov/ebooklib)**: Criação de arquivos EPUB.
- **[Pollinations.ai](https://pollinations.ai/)**: Geração dinâmica de imagens.
- **[Pydantic](https://docs.pydantic.dev/)**: Validação de dados e modelos de configuração.
- **[HTTPX](https://www.python-httpx.org/)**: Requisições assíncronas de alta performance.

---

## 🎨 Exemplo de Fluxo

1. **Definição**: O usuário escolhe o tema "O Guia Definitivo do Python 2024".
2. **Setup**: O sistema define 7 capítulos e tom "Inspirador".
3. **Produção**: 
   - Gera o sumário.
   - Escreve cada capítulo.
   - O **Agente Revisor** lapida cada seção.
   - Gera imagens de ilustração para a capa e cada capítulo.
4. **Finalização**: Exporta `meu_ebook_premium.pdf` e `meu_ebook_premium.epub`.

---

## 📝 Notas de Versão
- Suporte para fontes Arial reais do Windows para garantir acentuação perfeita em PDF.
- Lógica de *retry* automática para lidar com limites de quota da API Gemini (Erro 429).

---

## 📄 Licença

Este projeto está sob a licença [MIT](LICENSE).

---
*Desenvolvido com ❤️ por Agentes de IA e você.*

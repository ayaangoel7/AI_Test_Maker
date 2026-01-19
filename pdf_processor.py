
import fitz  #type: ignore
from PIL import Image
import io
import numpy as np

class PDFProcessor:
    def __init__(self):
        self.page_samples = {
            10: (3, 5),
            25: (5, 10),
            50: (10, 20),
            100: (20, 40)
        }

    def process_pdf(self, pdf_path, marks):
        """Extract text and images from PDF based on marks"""
        doc = fitz.open(pdf_path)
        total_pages = len(doc)

        # Determine pages to sample
        min_pages, max_pages = self.page_samples[marks]
        pages_to_sample = min(max_pages, total_pages)
        pages_to_sample = max(min_pages, pages_to_sample)

        # Sample pages evenly
        if pages_to_sample >= total_pages:
            selected_pages = list(range(total_pages))
        else:
            step = total_pages / pages_to_sample
            selected_pages = [int(i * step) for i in range(pages_to_sample)]

        # Extract content
        text_content = []
        images = []

        for page_num in selected_pages:
            page = doc[page_num]

            # Extract text
            text = page.get_text()
            if text.strip():
                text_content.append(text)

            # Extract images
            image_list = page.get_images()
            for img_index, img in enumerate(image_list[:2]):  # Max 2 images per page
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]

                    # Convert to PIL Image and downscale
                    img_pil = Image.open(io.BytesIO(image_bytes))
                    img_pil = img_pil.convert('RGB')
                    img_pil.thumbnail((224, 224), Image.Resampling.LANCZOS)

                    # Convert to array for embedding
                    img_array = np.array(img_pil)
                    images.append({
                        'page': page_num,
                        'index': img_index,
                        'array': img_array,
                        'size': img_pil.size
                    })
                except:
                    continue

        doc.close()

        # Chunk text into 2-3k token segments (approx 8-12k chars)
        combined_text = "\n\n".join(text_content)
        chunks = self.chunk_text(combined_text, chunk_size=10000)

        return {
            'text_chunks': chunks,
            'images': images,
            'total_pages': total_pages,
            'sampled_pages': len(selected_pages)
        }

    def chunk_text(self, text, chunk_size=10000):
        """Split text into chunks"""
        chunks = []
        current_chunk = ""

        # Split by paragraphs
        paragraphs = text.split('\n\n')

        for para in paragraphs:
            if len(current_chunk) + len(para) < chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = para + "\n\n"

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks if chunks else [text[:chunk_size]]

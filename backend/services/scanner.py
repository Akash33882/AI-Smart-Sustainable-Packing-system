import re,io
from ..errors import APIError
CODE_NAMES={'PET':'Polyethylene terephthalate','HDPE':'High-density polyethylene','PVC':'Polyvinyl chloride','LDPE':'Low-density polyethylene','PP':'Polypropylene','PS':'Polystyrene','OTHER':'Other plastics (composition unknown)'}
NUM_CODES=dict(zip('1234567',CODE_NAMES))
WARNING='Visible markings are candidate identifiers only. Confirm with supplier documentation; no inference of food-contact safety or multilayer composition.'
def extract_matches(text):
    found={}
    for match in re.finditer(r'\b(PETE?|HDPE|PVC|LDPE|PP|PS|OTHER)\b',text,re.I):
        code=match.group().upper().replace('PETE','PET'); found[code]={'code':code,'material_name':CODE_NAMES[code],'evidence':match.group()}
    for match in re.finditer(r'\b(?:RIC|RESIN\s+CODE|RECYCLING\s+CODE)\s*[:#-]?\s*([1-7])\b',text,re.I):
        code=NUM_CODES[match.group(1)]; found.setdefault(code,{'code':code,'material_name':CODE_NAMES[code],'evidence':match.group()})
    return list(found.values())
def result(status,text='',confidence=None,warnings=()):
    return {'status':status,'extracted_text':text,'candidate_matches':extract_matches(text),'confidence':confidence,'requires_confirmation':True,'warnings':[WARNING,*warnings]}
def scan_image(data,content_type,settings):
    if content_type not in ('image/png','image/jpeg','image/webp'): raise APIError(415,'UNSUPPORTED_IMAGE','Use PNG, JPEG or WebP images')
    if not data: raise APIError(422,'EMPTY_IMAGE','Image is empty')
    if len(data)>settings.max_upload_bytes: raise APIError(413,'IMAGE_TOO_LARGE','Image exceeds 5 MiB')
    try:
        from PIL import Image,ImageOps
        with Image.open(io.BytesIO(data)) as img:
            if {'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp'}.get(img.format)!=content_type: raise ValueError('Mismatched format')
            if img.width*img.height>16_000_000: raise ValueError('Too many pixels')
            img.verify()
        with Image.open(io.BytesIO(data)) as img: image=ImageOps.exif_transpose(img).convert('L'); image.thumbnail((2400,2400))
    except ImportError: return result('unavailable',warnings=['Pillow unavailable; use manual_text.'])
    except Exception as exc: raise APIError(422,'INVALID_IMAGE','Image is invalid, mismatched or too large in pixel dimensions') from exc
    try:
        import pytesseract
        if settings.tesseract_cmd: pytesseract.pytesseract.tesseract_cmd=settings.tesseract_cmd
        d=pytesseract.image_to_data(image,output_type=pytesseract.Output.DICT,timeout=8)
        words=[]; scores=[]
        for word,conf in zip(d['text'],d['conf']):
            if word.strip():
                words.append(word); c=float(conf)
                if 0<=c<=100: scores.append(c)
        text=' '.join(words)[:10000]
        return result('success' if text else 'no_text',text,round(sum(scores)/len(scores),2) if scores else None,['Confidence measures OCR text recognition only, not material identification.'] if text else ['No text detected; enter label manually.'])
    except Exception: return result('unavailable',warnings=['Tesseract unavailable or OCR failed; use manual_text.'])

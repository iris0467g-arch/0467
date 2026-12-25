import pypdfium2 as pdf
from PIL import Image
from pathlib import Path
d=pdf.PdfDocument(next(Path().glob('*E1-E10.pdf')))
m=Image.new('RGB',(4*265,380*((len(d)+3)//4)),'#ccc')
for i,p in enumerate(d):
 s=p.get_textpage().get_text_range()
 print(i+1,len(s),s[57:69],s[-44:-22])
 im=p.render(scale=.44).to_pil();m.paste(im,(i%4*265,i//4*380))
m.save('e10_check.png')

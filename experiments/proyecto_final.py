"""Ejecuta y guarda la misma simulación utilizada por el panel."""
import argparse
import json
from pathlib import Path
from PIL import Image
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import demo_text,demo_image,text_source,image_source
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import save_experiment,load_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--text',type=Path)
    source.add_argument('--image',type=Path)
    source.add_argument('--load-experiment',type=Path)
    source.add_argument('--demo',choices=('text','image'),default='text')
    parser.add_argument('--output',type=Path,default=Path('resultados/proyecto_final'))
    parser.add_argument('--label',default='experimento')
    args = parser.parse_args()
    config = LinkConfig()
    if args.load_experiment:
        data,config = load_experiment(args.load_experiment)
    elif args.text:
        data = text_source(args.text.read_text(encoding='utf-8'))
    elif args.image:
        with Image.open(args.image) as image:
            data = image_source(image)
    else:
        data = demo_image() if args.demo=='image' else demo_text()
    if args.config:
        payload = json.loads(args.config.read_text(encoding='utf-8'))
        config = LinkConfig.from_dict(payload.get('config',payload))
    result = simulate(data,config)
    path = save_experiment(result,args.output,args.label)
    print(json.dumps(result.metrics,ensure_ascii=False,indent=2))
    print(f'Guardado en: {path}')


if __name__=='__main__':
    main()

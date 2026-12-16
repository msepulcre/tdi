"""Ejecuta y guarda la misma simulación utilizada por el panel."""
import argparse
from dataclasses import replace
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
    parser.add_argument('--delivery-mode',choices=('visualize','reliable'))
    parser.add_argument('--max-retransmissions',type=int)
    parser.add_argument('--feedback-symbols',type=int)
    parser.add_argument('--turnaround-symbols',type=int)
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
        config = LinkConfig.from_saved_dict(payload) if 'schema' in payload else LinkConfig.from_dict(payload.get('config',payload))
    overrides = {name:getattr(args,name) for name in ('delivery_mode','max_retransmissions',
                 'feedback_symbols','turnaround_symbols') if getattr(args,name) is not None}
    try:
        config = replace(config,**overrides).validate()
    except ValueError as error:
        parser.error(str(error))
    result = simulate(data,config)
    path = save_experiment(result,args.output,args.label)
    print(json.dumps(result.metrics,ensure_ascii=False,indent=2))
    print(f'Guardado en: {path}')


if __name__=='__main__':
    main()

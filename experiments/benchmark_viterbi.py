"""Compara tiempos sobre las mismas observaciones; no es un test de velocidad."""
import argparse
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter
import numpy as np
from tdi.channel_coding.convolutional import convolutional_encode, convolutional_decode
from tdi.channel_coding.convolutional_reference import convolutional_decode as reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bits',type=int,default=2000)
    parser.add_argument('--repetitions',type=int,default=3)
    parser.add_argument('--output',type=Path,default=Path('resultados/benchmark_viterbi.json'))
    args = parser.parse_args()
    g = ('1011011','1111001')
    rng = np.random.default_rng(20261211)
    bits = rng.integers(0,2,args.bits,dtype=np.uint8)
    encoded = convolutional_encode(bits,g)
    received = encoded ^ (rng.random(encoded.size)<.02).astype(np.uint8)
    convolutional_decode(received,g,35)  # Precálculo fuera de la medida.
    rows = {}
    outputs = {}
    for name,function in [('numpy',convolutional_decode),('FECConv',reference)]:
        times = []
        for _ in range(args.repetitions):
            start = perf_counter()
            outputs[name] = function(received,g,35)
            times.append(perf_counter()-start)
        rows[name] = {'seconds':times,'median_seconds':median(times),
                      'decoded_bits':len(outputs[name]),
                      'errors':int(np.count_nonzero(outputs[name] != bits[:len(outputs[name])]))}
    report = {'python':platform.python_version(),'numpy':np.__version__,
              'platform':platform.platform(),'information_bits':args.bits,'seed':20261211,'generators':g,
              'decision_depth':35,'measurements':rows,
              'speedup':rows['FECConv']['median_seconds']/rows['numpy']['median_seconds'],
              'same_decisions_this_sample':bool(np.array_equal(outputs['numpy'],outputs['FECConv'])),
              'note':'Estado inicial cero en NumPy; empates/inicialización pueden diferir de FECConv.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()

# Prueba de concepto: SVD truncada y RPCA para reducir ruido de transporte en voz

Proyecto de Metodología de la investigación (UDFJC, 2026-3). Autores: Sara Nicolle Martínez Moreno, Nahin José Peñaranda Mejía y Johan Sebastián Gutiérrez Pérez.

Este repositorio compara cinco métodos de realce de voz sobre mezclas de voz limpia con ruido de bus, metro y estación:

- Sustracción espectral con sobresustracción (Boll, 1979; Berouti et al., 1979).
- MMSE-STSA con SNR a priori por decisión dirigida (Ephraim y Malah, 1984).
- SVD truncada de rango 1 y de rango elegido con el umbral de Gavish y Donoho (2014).
- RPCA resuelto con ALM inexacto (Lin et al., 2010), con λ = 1/√máx(F, T) (Candès et al., 2011).

Todos trabajan sobre la magnitud de la STFT (512 muestras, avance de 128, 16 kHz) y usan la fase de la mezcla.

## Archivos

- `realce.py`: STFT, mezclas, métodos y SI-SDR.
- `experimento.py`: 12 frases x 3 ruidos x 4 SNR (-5, 0, 5 y 10 dB) = 144 mezclas. Calcula PESQ de banda ancha, STOI y SI-SDR.
- `figuras.py`: figuras de la ponencia (energía por rango, métricas por SNR, espectrogramas y sensibilidad al rango).
- `resultados.csv`: resultados de la corrida usada en la ponencia.
- `prueba_concepto.ipynb`: el mismo flujo para Google Colab, con la WER de Whisper.

## Datos

Se usan archivos de MS-SNSD (Reddy et al., 2019), https://github.com/microsoft/MS-SNSD:

- Voz: `clean_test/clnsp1.wav`, `clnsp10.wav` a `clnsp19.wav` y `clnsp2.wav`.
- Ruido: `noise_train/Bus_1.wav`, `Metro_1.wav` y `Station_1.wav` (y `Traffic_1.wav` para la figura de rango).

Los audios no se suben a este repositorio. El notebook los descarga.

## Cómo correrlo

```
pip install numpy scipy matplotlib pandas soundfile pesq pystoi
python experimento.py . data resultados.csv
python figuras.py . data fig resultados.csv
```

La carpeta `data` debe tener las subcarpetas `clean` y `noise` con los archivos de arriba. Las mezclas usan semillas fijas, así que los números se repiten en cada corrida.

# Realce de voz en el transporte público con métodos de bajo rango

Software del proyecto de investigación *Reducción de ruido no estacionario en voz contaminada con ruido del transporte público de Bogotá mediante SVD truncada y RPCA*.

Universidad Distrital Francisco José de Caldas · Metodología de la investigación, 2026-3
Sara Nicolle Martínez Moreno · Nahin José Peñaranda Mejía · Johan Sebastián Gutiérrez Pérez

![Pestaña Resultado](docs/resultado.png)

## Qué hace

La aplicación toma una señal de voz con ruido, la limpia con varios métodos y los compara escuchando, viendo los espectrogramas y midiendo PESQ, STOI y SI-SDR. Ninguno de los métodos usa redes neuronales ni detector de actividad de voz.

| Método | Idea |
|---|---|
| **SVD con perfil de ruido** | Se toma la base espectral de rango r de un tramo de ruido solo (grabado antes en el mismo lugar) y se resta de la mezcla la parte que cae en esa base. |
| **SVD truncada** | La aproximación de rango r de todo el espectrograma se toma como ruido (Eckart-Young). |
| **SVD por bloques** | La misma SVD truncada en bloques de 1 a 2 s con traslape, para seguir al ruido que cambia. |
| **RPCA** | Separa bajo rango (ruido) y matriz rala (voz) por ALM inexacto (Lin et al., 2010) con λ = 1/√máx(F, T) (Candès et al., 2011). |
| MMSE-STSA | Línea base estadística (Ephraim y Malah, 1984). |
| Sustracción espectral | Línea base clásica (Boll, 1979; Berouti et al., 1979). |

El rango **r** sale del objetivo específico 2: es el número de valores singulares del espectrograma del **ruido solo** que concentran el 90 % de su energía. En los ruidos de bus, metro y estación ese número es 1 a 3, mientras que la voz necesita unos 10.

## Instalación

Necesitas Python 3.10 o más reciente.

**Windows**: doble clic en `iniciar.bat`.
**macOS o Linux**: `./iniciar.sh`.

Los dos scripts crean un entorno virtual en `.venv`, instalan las dependencias la primera vez y abren la aplicación en el navegador (http://localhost:8501).

A mano:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

> **PESQ en Windows.** El paquete `pesq` se compila al instalarlo y en Windows necesita las [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/). Si no las tienes, borra la línea `pesq` de `requirements.txt`: la aplicación funciona igual y muestra PESQ como "n/d". Las tablas del experimento ya traen PESQ calculado.

Los audios de ejemplo vienen en el repositorio (`datos/ms-snsd/`), así que la aplicación funciona sin Internet.

## Cómo se usa

En la barra lateral:

1. **Señal de entrada**
   - *Mezcla controlada*: una frase de MS-SNSD más ruido de bus, metro, estación o tráfico a la SNR que elijas. Como se conoce la voz limpia, se calculan las métricas. El ruido de referencia es otro tramo de la misma grabación de ruido.
   - *Subir un audio* o *Grabar con el micrófono*: cualquier grabación con ruido. Sin voz limpia no hay métricas, pero sí audio y espectrogramas. El ruido de referencia es el tramo inicial sin voz (por defecto 1 s) o un archivo aparte con ruido solo.
2. **Métodos** a comparar y, en *Parámetros*, cómo se elige r, el umbral de energía, el tamaño del bloque, el piso espectral y el factor de λ.

Pestañas:

- **Resultado**: reproductores y descarga de cada salida, tabla de métricas, mejora frente a la entrada y espectrogramas en la misma escala.
- **Estructura de rango**: energía acumulada de los valores singulares del ruido, la voz y la mezcla, con el r elegido.
- **Descomposición**: |Y|, el ruido estimado L y la voz realzada.
- **Experimento**: resultados de las 144 mezclas, por SNR y por ruido, con la prueba de Wilcoxon pareada entre dos métodos, y un botón para correr una versión corta en vivo.
- **Acerca del proyecto**: pregunta, hipótesis, método y referencias.

![Pestaña Experimento](docs/experimento.png)

## Guion sugerido para la sustentación (unos 8 minutos)

1. **Mezcla controlada, bus a 0 dB**, métodos SVD con perfil, SVD truncada y MMSE-STSA. Escuchar voz limpia, señal con ruido y las tres salidas. Señalar la mejora de SI-SDR.
2. **Estructura de rango**: el ruido llega al 90 % de su energía con 1 valor singular y la voz necesita 11. Ese es el supuesto del proyecto (objetivo 2).
3. **Descomposición** con SVD con perfil de ruido: el ruido estimado L es casi una franja fija en frecuencia y la voz queda en la salida.
4. **Bajar la SNR a -5 dB**: la SVD con perfil sigue por encima de MMSE-STSA en SI-SDR.
5. **Experimento**: gráfica de SI-SDR por SNR y Wilcoxon *SVD con perfil de ruido* contra *MMSE-STSA* a -5 dB (gana en 36 de 36 mezclas). Cambiar la métrica a STOI para mostrar con honestidad dónde no se cumple la hipótesis.
6. **Grabar con el micrófono** unos segundos en el salón, dejando 1 s de silencio al inicio, y procesarlo en vivo.

## Resultados (144 mezclas)

12 frases de MS-SNSD × ruidos de bus, metro y estación × SNR de -5, 0, 5 y 10 dB. Semillas fijas: "Sin procesar", "Sustracción espectral", "MMSE-STSA", "SVD truncada r=1" y "RPCA" dan los mismos números de la ponencia de la segunda entrega. Datos completos en `resultados/resultados_final.csv`.

SI-SDR medio (dB, más alto es mejor):

| Método | -5 dB | 0 dB | 5 dB | 10 dB |
|:--|--:|--:|--:|--:|
| Sin procesar | -5,02 | 0,00 | 5,00 | 10,00 |
| Sustracción espectral | -2,62 | 2,72 | 7,43 | 12,62 |
| MMSE-STSA | -1,27 | 3,99 | 8,57 | 13,71 |
| SVD truncada r=1 | 2,65 | 5,29 | 4,96 | 5,46 |
| SVD truncada (r por energía) | 1,79 | 4,02 | 4,18 | 4,05 |
| SVD por bloques | 0,87 | 2,19 | 2,55 | 2,91 |
| **SVD con perfil de ruido** | **3,27** | **7,71** | **11,98** | **15,47** |
| RPCA | -3,44 | 1,50 | 5,26 | 8,25 |

PESQ y STOI medios:

| Método | PESQ -5 | PESQ 0 | PESQ 5 | PESQ 10 | STOI -5 | STOI 0 | STOI 5 | STOI 10 |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| Sin procesar | 1,19 | 1,37 | 1,68 | 2,12 | 0,802 | 0,879 | 0,943 | 0,973 |
| Sustracción espectral | 1,28 | 1,51 | 1,91 | 2,45 | 0,809 | 0,887 | 0,949 | 0,975 |
| MMSE-STSA | 1,34 | 1,58 | 2,00 | 2,49 | 0,799 | 0,875 | 0,936 | 0,965 |
| SVD truncada r=1 | 1,25 | 1,42 | 1,55 | 1,68 | 0,759 | 0,823 | 0,861 | 0,870 |
| SVD con perfil de ruido | 1,28 | 1,54 | 1,92 | 2,40 | 0,770 | 0,848 | 0,914 | 0,939 |
| RPCA | 1,25 | 1,43 | 1,73 | 2,10 | 0,753 | 0,825 | 0,885 | 0,913 |

Lo que dicen los datos:

- **La SVD con perfil de ruido tiene la mayor SI-SDR en todas las SNR.** Frente a MMSE-STSA la mediana de la diferencia es de +2,4 a +3,4 dB; la prueba de Wilcoxon pareada da p < 0,001 de -5 a 5 dB y p = 0,09 a 10 dB.
- **En PESQ queda cerca de MMSE-STSA pero un poco por debajo** (mediana de -0,03 a -0,07; p < 0,01 de -5 a 5 dB).
- **Ningún método de bajo rango sube la STOI** respecto a la señal sin procesar. La parte de la hipótesis sobre STOI no se cumple con estos datos.
- La SVD truncada sobre la mezcla completa empeora a SNR altas, porque cuando la voz domina, la primera componente es la voz y se resta. Usar la base del ruido solo, y no la de la mezcla, corrige ese problema.
- La SVD por bloques y el r por energía aplicados a la mezcla no mejoraron sobre r = 1.

Limitaciones: voz en inglés y ruido de MS-SNSD, no grabaciones de Bogotá; 12 frases; la WER con Whisper está en el notebook de la prueba de concepto pero no se calculó aquí.

## Reproducir el experimento

```bash
python -m realce_voz.experimento --salida resultados/resultados_final.csv
```

Tarda unos 3 minutos con 4 núcleos.

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```

Las pruebas verifican, entre otras cosas, que la STFT se invierte, que las mezclas tienen la SNR pedida, que el RPCA recupera una matriz de bajo rango más una rala conocida y que se reproducen los números de la ponencia.

## Estructura

```
app.py                    interfaz (Streamlit)
realce_voz/
  espectro.py             STFT de 512 muestras (32 ms), avance de 128 (8 ms), 16 kHz
  metodos.py              los seis métodos y la función procesar()
  rango.py                energía acumulada, r por energía, umbral de Gavish-Donoho
  datos.py                carga de audio, mezclas a SNR exacta, tramo de ruido de referencia
  metricas.py             PESQ, STOI y SI-SDR
  experimento.py          experimento completo y prueba de Wilcoxon
  graficas.py             figuras de Plotly
datos/ms-snsd/            audios de ejemplo (FLAC sin pérdida) y licencia MIT de MS-SNSD
resultados/               resultados_final.csv y resultados_ponencia.csv
tests/                    pruebas con pytest
```

## Datos

Los audios de `datos/ms-snsd/` son de MS-SNSD (Reddy et al., 2019), https://github.com/microsoft/MS-SNSD, licencia MIT (copia en `datos/ms-snsd/LICENSE`): las frases `clean_test/clnsp1.wav`, `clnsp2.wav` y `clnsp10.wav` a `clnsp19.wav`, y los ruidos `noise_train/Bus_1.wav`, `Metro_1.wav`, `Station_1.wav` y `Traffic_1.wav`, convertidos a FLAC sin cambiar las muestras.

## Referencias

- Berouti, M., Schwartz, R. y Makhoul, J. (1979). Enhancement of speech corrupted by acoustic noise. *ICASSP*, 208-211.
- Boll, S. F. (1979). Suppression of acoustic noise in speech using spectral subtraction. *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 27(2), 113-120.
- Candès, E. J., Li, X., Ma, Y. y Wright, J. (2011). Robust principal component analysis? *Journal of the ACM*, 58(3), artículo 11.
- Ephraim, Y. y Malah, D. (1984). Speech enhancement using a minimum mean-square error short-time spectral amplitude estimator. *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 32(6), 1109-1121.
- Gavish, M. y Donoho, D. L. (2014). The optimal hard threshold for singular values is 4/√3. *IEEE Transactions on Information Theory*, 60(8), 5040-5053.
- Le Roux, J., Wisdom, S., Erdogan, H. y Hershey, J. R. (2019). SDR – half-baked or well done? *ICASSP*, 626-630.
- Lin, Z., Chen, M. y Ma, Y. (2010). The augmented Lagrange multiplier method for exact recovery of corrupted low-rank matrices. arXiv:1009.5055.
- Martin, R. (2001). Noise power spectral density estimation based on optimal smoothing and minimum statistics. *IEEE Transactions on Speech and Audio Processing*, 9(5), 504-512.
- Reddy, C. K. A., Beyrami, E., Pool, J., Cutler, R., Srinivasan, S. y Gehrke, J. (2019). A scalable noisy speech dataset and online subjective test framework. *Interspeech 2019*, 1816-1820.
- Rix, A. W., Beerends, J. G., Hollier, M. P. y Hekstra, A. P. (2001). Perceptual evaluation of speech quality (PESQ). *ICASSP*, 749-752.
- Taal, C. H., Hendriks, R. C., Heusdens, R. y Jensen, J. (2011). An algorithm for intelligibility prediction of time-frequency weighted noisy speech. *IEEE Transactions on Audio, Speech, and Language Processing*, 19(7), 2125-2136.

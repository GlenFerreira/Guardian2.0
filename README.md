# Guardian2 - Cabeça InMoov I2

## Visão Geral
Este projeto controla a cabeça de um robô InMoov I2 utilizando um Arduino (com placa PCA9685) e uma interface gráfica Python. O sistema permite controlar boca, pescoço, olhos e pálpebras, com configuração flexível de limites e posições padrão para cada servo.

---

## Hardware Utilizado
- **Arduino Micro** (ou similar)
- **Placa PCA9685** (expansor PWM para múltiplos servos)
- **Servos**:
  - Boca: MG946R (canal 0)
  - Pescoço: HS-815BB (canal 1)
  - Olhos e pálpebras: SG90 (canais 2 a 9)
- **Conexão USB** entre Arduino e computador

---

## Mapeamento dos Servos (PCA9685)
| Nome                | Canal | Modelo   |
|---------------------|-------|----------|
| Boca                | 0     | MG946R   |
| Pescoço             | 1     | HS-815BB |
| Olho 1 Y            | 2     | SG90     |
| Olho 1 X            | 3     | SG90     |
| Olho 2 Y            | 4     | SG90     |
| Olho 2 X            | 5     | SG90     |
| Pálpebra 1 Cima     | 6     | SG90     |
| Pálpebra 1 Baixo    | 7     | SG90     |
| Pálpebra 2 Cima     | 8     | SG90     |
| Pálpebra 2 Baixo    | 9     | SG90     |

---

## Funcionamento Geral
- O Arduino recebe comandos via serial no formato:
  
  `S,<canal>,<posição>,<canal>,<posição>,...\n`
  
  Exemplo: `S,0,90,1,60,2,120,3,90,4,90,5,90,6,90,7,90,8,90,9,90\n`
- Cada par canal/posição move o respectivo servo para o ângulo desejado (0-180°).
- O Arduino não espera o servo chegar ao destino; apenas envia o pulso PWM.

---

## Interface Python
- Desenvolvida com Tkinter.
- Permite selecionar a porta COM e conectar/desconectar.
- Interface organizada em abas:
  - **Cabeça**: Boca e Pescoço
  - **Olhos**: Olho 1 Y/X, Olho 2 Y/X
  - **Pálpebras**: Pálpebra 1/2 Cima/Baixo
- Para cada servo:
  - Slider para controle manual
  - Campos para definir limites (min, max) e posição default
  - Valor atual exibido ao lado do slider
- Botões:
  - **Salvar Configuração**: salva todos os parâmetros no arquivo `servos_config.json`
  - **Default**: move todos os servos para a posição default

---

## Arquivo de Configuração (`servos_config.json`)
Estrutura exemplo:
```json
{
  "Boca": {"min": 37, "max": 130, "default": 37},
  "Pescoço": {"min": 45, "max": 77, "default": 61},
  "Olho 1 Y": {"min": 0, "max": 180, "default": 90},
  "Olho 1 X": {"min": 0, "max": 180, "default": 90},
  "Olho 2 Y": {"min": 0, "max": 180, "default": 90},
  "Olho 2 X": {"min": 0, "max": 180, "default": 90},
  "Pálpebra 1 Cima": {"min": 0, "max": 180, "default": 90},
  "Pálpebra 1 Baixo": {"min": 0, "max": 180, "default": 90},
  "Pálpebra 2 Cima": {"min": 0, "max": 180, "default": 90},
  "Pálpebra 2 Baixo": {"min": 0, "max": 180, "default": 90}
}
```
- O nome do servo deve bater com o usado na interface (acentuação e maiúsculas/minúsculas são tratados automaticamente).
- O arquivo é salvo e carregado automaticamente pela interface.

---

## Expansão e Customização
- Para adicionar novos servos:
  - Adicione o canal no Arduino e no Python (na lista `SERVOS` e em `DEFAULT_LIMITS`).
  - A interface e o protocolo já suportam múltiplos servos.
- Para alterar limites ou posições default, use a interface gráfica e salve a configuração.

---

## Dependências Python
- `tkinter`
- `pyserial`

Instale com:
```
pip install pyserial
```

---

## Observações Importantes
- Sempre envie comandos para todos os canais conectados para evitar ruídos ou tremores em servos não controlados.
- O Arduino não possui feedback dos servos; ajuste os limites conforme o hardware para evitar travamentos.
- O sistema é facilmente expansível para mais servos ou funções.

---

## Estrutura dos Arquivos
- `arduino.ino`: Código do Arduino para controle dos servos via PCA9685.
- `interface.py`: Interface gráfica Python para controle dos servos.
- `servos_config.json`: Arquivo de configuração dos limites e posições default dos servos.
- `MapeamentoServos.md`: Mapeamento dos canais, nomes e modelos dos servos.

---

## Autor e Suporte
Projeto desenvolvido para controle de cabeça InMoov I2. Para dúvidas, sugestões ou expansão, consulte o código e este README. O projeto está pronto para ser entendido e expandido por humanos ou IAs! 
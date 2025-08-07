#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// Mapeamento dos canais conforme MapeamentoServos.md
#define BOCA_CHANNEL 0        // MG946R
#define NECK_CHANNEL 1        // HS-815BB
#define OLHO1_Y_CHANNEL 2     // SG90
#define OLHO1_X_CHANNEL 3     // SG90
#define OLHO2_Y_CHANNEL 4     // SG90
#define OLHO2_X_CHANNEL 5     // SG90
#define PALP1_CIMA_CHANNEL 6  // SG90
#define PALP1_BAIXO_CHANNEL 7 // SG90
#define PALP2_CIMA_CHANNEL 8  // SG90
#define PALP2_BAIXO_CHANNEL 9 // SG90
// Adicione mais canais se necessário

// Parâmetros típicos de pulso para servos (ajuste conforme necessário)
#define SERVOMIN  150 // valor mínimo do pulso
#define SERVOMAX  600 // valor máximo do pulso

Adafruit_PWMServoDriver pca9685 = Adafruit_PWMServoDriver();

void setup() {
  Serial.begin(115200);
  pca9685.begin();
  pca9685.setPWMFreq(50); // Frequência típica de servo
}

// Converte ângulo (0-180) para pulso PWM
uint16_t angleToPulse(int ang) {
  return map(ang, 0, 180, SERVOMIN, SERVOMAX);
}

void loop() {
  static String input = "";
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      processCommand(input);
      input = "";
    } else if (c != '\r') {
      input += c;
    }
  }
}

void processCommand(String cmd) {
  // Espera comando no formato: S,<canal>,<pos>,<canal>,<pos>...\n
  if (!cmd.startsWith("S,")) return;
  cmd = cmd.substring(2); // Remove o 'S,'

  int idx = 0;
  int values[20]; // até 10 servos por comando
  int n = 0;
  while (cmd.length() > 0 && n < 20) {
    int sep = cmd.indexOf(',');
    String val = (sep == -1) ? cmd : cmd.substring(0, sep);
    values[n++] = val.toInt();
    if (sep == -1) break;
    cmd = cmd.substring(sep + 1);
  }
  // Processa pares canal/posição
  for (int i = 0; i + 1 < n; i += 2) {
    int canal = values[i];
    int pos = values[i + 1];
    pos = constrain(pos, 0, 180);
    // Envia para o canal correto
    pca9685.setPWM(canal, 0, angleToPulse(pos));
  }
}

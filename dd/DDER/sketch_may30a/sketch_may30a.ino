#include <Servo.h>

#define LED_PIN 9
#define BUZZER_PIN 8
#define SERVO_PIN 6
#define MOT_PIN 12

Servo brakeServo;

String serialInput = "";
bool lastIsTired = false;
bool lastIsAsleep = false;
bool lastIsDanger = false;

void setup() {
  Serial.begin(9600);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(MOT_PIN, OUTPUT);

  brakeServo.attach(SERVO_PIN);
  brakeServo.write(130);

  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(MOT_PIN, LOW);
}

void loop() {
  if (Serial.available()) {
    serialInput = Serial.readStringUntil('\n');
    serialInput.trim();

    bool isTired = (serialInput == "Tired");
    bool isAsleep = (serialInput == "Asleep");
    bool isDanger = (serialInput == "Danger");

    // Servo moves for Danger state
    if (isDanger != lastIsDanger) {
      if (isDanger) {
        brakeServo.write(0);  // Move servo to braking position (0°)
      } else {
        brakeServo.write(130); // Move servo back to initial position (130°)
      }
      lastIsDanger = isDanger;
    }

    // Buzzer and Mot pin for Asleep
    if (isAsleep != lastIsAsleep) {
      digitalWrite(BUZZER_PIN, isAsleep ? HIGH : LOW);
      digitalWrite(MOT_PIN, isAsleep ? HIGH : LOW);
      lastIsAsleep = isAsleep;
    }

    // LED blinking for Tired
    if (isTired != lastIsTired) {
      lastIsTired = isTired;
      if (!isTired) digitalWrite(LED_PIN, LOW);
    }
  }

  // Blink LED if tired
  if (lastIsTired) {
    static unsigned long lastBlink = 0;
    static bool ledState = false;
    unsigned long now = millis();
    if (now - lastBlink >= 300) {
      ledState = !ledState;
      digitalWrite(LED_PIN, ledState);
      lastBlink = now;
    }
  }
}

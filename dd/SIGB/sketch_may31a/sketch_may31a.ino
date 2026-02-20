const int ledPins[] = {2, 3, 4, 5, 6};
const int numLeds = 5;

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < numLeds; i++) {
    pinMode(ledPins[i], OUTPUT);
    digitalWrite(ledPins[i], LOW);
  }
}

void loop() {
  if (Serial.available() > 0) {
    String line = Serial.readStringUntil('\n');
    line.trim(); // remove whitespace/newline

    // Check if the line is for the right hand
  if (line.startsWith("Right:")) {
      int colonIndex = line.indexOf(':');
      if (colonIndex != -1 && line.length() > colonIndex + 1) {
        String numberStr = line.substring(colonIndex + 1);
        numberStr.trim();
        int count = numberStr.toInt();

        if (count >= 0 && count <= numLeds) {
          // Light up LEDs accordingly
          for (int i = 0; i < numLeds; i++) {
            if (i < count) {
              digitalWrite(ledPins[i], HIGH);
            } else {
              digitalWrite(ledPins[i], LOW);
            }
          }
        }
      }
    }
  }
}

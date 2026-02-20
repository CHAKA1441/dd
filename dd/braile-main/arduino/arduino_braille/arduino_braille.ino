#include <Servo.h>

// Pins for the six servos (adjust as needed)
const int servoPins[6] = {3, 5, 6, 9, 10, 11};
Servo servos[6];

// Default angles: flat and raised. These can be customized per-servo below.
const int DEFAULT_ANGLE_FLAT = 0;
const int DEFAULT_ANGLE_RAISED = 90;
// Per-servo angles (can be tuned per-mechanism). Initialized from defaults in setup().
int ANGLE_FLAT_ARR[6];
int ANGLE_RAISED_ARR[6];
// Timing (milliseconds) for showing a character and resting
const unsigned long DISPLAY_MS = 700;
const unsigned long REST_MS = 300;
// For servos that need inverted movement, set true. Here pins 9,10,11 are inverted.
const bool INVERT_SERVO[6] = { false, false, false, true, true, true };

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < 6; i++) {
    servos[i].attach(servoPins[i]);
  }
  // Initialize per-servo angle arrays and apply inversion mapping
  for (int i = 0; i < 6; i++) {
    ANGLE_FLAT_ARR[i] = DEFAULT_ANGLE_FLAT;
    ANGLE_RAISED_ARR[i] = DEFAULT_ANGLE_RAISED;
    if (INVERT_SERVO[i]) {
      // swap so logical 'raised' maps to physical flat and vice-versa
      int tmp = ANGLE_FLAT_ARR[i];
      ANGLE_FLAT_ARR[i] = ANGLE_RAISED_ARR[i];
      ANGLE_RAISED_ARR[i] = tmp;
    }
    // Set initial position to the configured flat angle for each servo
    servos[i].write(ANGLE_FLAT_ARR[i]);
  }
  delay(500);
  Serial.println("READY");
}

// Small conversion table: map character -> 6-char string like "100010"
struct BrailleMap { char ch; const char *bits; };

// Map derived from braille_map.py (basic letters, digits and punctuation)
const BrailleMap MAP[] = {
  {' ', "000000"},
  {'a', "100000"},
  {'b', "110000"},
  {'c', "100100"},
  {'d', "100110"},
  {'e', "100010"},
  {'f', "110100"},
  {'g', "110110"},
  {'h', "110010"},
  {'i', "010100"},
  {'j', "010110"},
  {'k', "101000"},
  {'l', "111000"},
  {'m', "101100"},
  {'n', "101110"},
  {'o', "101010"},
  {'p', "111100"},
  {'q', "111110"},
  {'r', "111010"},
  {'s', "011100"},
  {'t', "011110"},
  {'u', "101001"},
  {'v', "111001"},
  {'w', "010111"},
  {'x', "101101"},
  {'y', "101111"},
  {'z', "101011"},
  {',', "010000"},
  {';', "011000"},
  {':', "010100"},
  {'.', "010011"},
  {'?', "010010"},
  {'!', "011010"},
  {'-', "001001"},
  {'\'', "000001"},
  {'\"', "010001"},
  {'(', "011011"},
  {')', "011011"},
  {'0', "010110"},
  {'1', "100000"},
  {'2', "110000"},
  {'3', "100100"},
  {'4', "100110"},
  {'5', "100010"},
  {'6', "110100"},
  {'7', "110110"},
  {'8', "110010"},
  {'9', "010100"}
};

const int MAP_LEN = sizeof(MAP) / sizeof(MAP[0]);

// Return pointer to 6-char string for character c (lowercased). If not found, returns "000000".
const char *charToBraille(char c) {
  if (c >= 'A' && c <= 'Z') c = c - 'A' + 'a';
  for (int i = 0; i < MAP_LEN; i++) {
    if (MAP[i].ch == c) return MAP[i].bits;
  }
  return "000000";
}

void displayPattern(const char *bits) {
  int targets[6];
  for (int i = 0; i < 6; i++) {
    char b = bits[i];
    if (b == '1') targets[i] = ANGLE_RAISED_ARR[i];
    else targets[i] = ANGLE_FLAT_ARR[i];
  }
  for (int i = 0; i < 6; i++) servos[i].write(targets[i]);
  delay(DISPLAY_MS);
  for (int i = 0; i < 6; i++) servos[i].write(ANGLE_FLAT_ARR[i]);
  delay(REST_MS);
}

void loop() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;

  // If host sends a single 6-char 0/1 pattern, display it directly
  if (line.length() == 6) {
    bool all01 = true;
    for (int i = 0; i < 6; i++) {
      char c = line.charAt(i);
      if (c != '0' && c != '1') { all01 = false; break; }
    }
    if (all01) {
      char buf[7];
      for (int i = 0; i < 6; i++) buf[i] = line.charAt(i);
      buf[6] = '\0';
      displayPattern(buf);
      Serial.println("ACK");
      return;
    }
  }

  // Otherwise treat the incoming line as plain text and display each character
  for (unsigned int idx = 0; idx < line.length(); idx++) {
    char c = line.charAt(idx);
    const char *bits = charToBraille(c);
    displayPattern(bits);
    // small acknowledgement per character (optional)
    Serial.print("CHAR:"); Serial.println(c);
  }
  Serial.println("DONE");
}

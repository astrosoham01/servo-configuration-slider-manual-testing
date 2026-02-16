#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// ============================================
// PCA9685 SERVO DRIVER SETUP
// ============================================
// SDA → Arduino A4
// SCL → Arduino A5
// Default I2C address is 0x40
Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// ============================================
// SERVO CHANNEL ASSIGNMENTS
// ============================================
#define SERVO_BASE      0  // Servo 1 - Base (Rotation around vertical axis) → Channel 0
#define SERVO_SHOULDER  1  // Servo 2 - Shoulder (Lower arm vertical movement) → Channel 1
#define SERVO_ELBOW     2  // Servo 3 - Elbow (Upper arm vertical movement) → Channel 2
#define SERVO_WRIST_PITCH 3 // Servo 4 - Wrist Pitch (End effector tilt up/down) → Channel 3
#define SERVO_WRIST_ROLL 4  // Servo 5 - Wrist Roll (End effector rotation) → Channel 4
#define SERVO_GRIPPER   5  // Servo 6 - Gripper (Open/Close mechanism) → Channel 5

// ============================================
// SERVO PULSE LENGTH SETTINGS (for MG996R)
// ============================================
#define SERVOMIN  150  // Minimum pulse length count (out of 4096) for 0 degrees
#define SERVOMAX  600  // Maximum pulse length count (out of 4096) for 180 degrees
#define SERVO_FREQ 50  // Analog servos run at ~50 Hz

// ============================================
// PER-SERVO SAFE ANGLE LIMITS (CRITICAL!)
// ============================================
// Adjust these after testing each servo with the slider tool.
// Start conservative, widen only when you're sure it's safe.
//                          Base  Shld  Elbw  WrPi  WrRo  Grip
const int SERVO_MIN_ANGLE[] = {  0,   45,   30,   0,    0,   80};
const int SERVO_MAX_ANGLE[] = {180,  135,  150, 180,  165,  140};
const int SERVO_HOME[]      = { 90,   90,   90,  90,    0,  140};

// ============================================
// FUNCTION TO CONVERT ANGLE TO PULSE LENGTH
// ============================================
int angleToPulse(int angle) {
  angle = constrain(angle, 0, 180);
  return map(angle, 0, 180, SERVOMIN, SERVOMAX);
}

// ============================================
// FUNCTION TO MOVE SERVO TO SPECIFIC ANGLE
// (with per-servo safety clamping)
// ============================================
void moveServo(uint8_t channel, int angle) {
  if (channel > 5) return; // Invalid channel guard
  
  int safeAngle = constrain(angle, SERVO_MIN_ANGLE[channel], SERVO_MAX_ANGLE[channel]);
  
  if (safeAngle != angle) {
    Serial.print("WARNING: Angle ");
    Serial.print(angle);
    Serial.print(" clamped to ");
    Serial.print(safeAngle);
    Serial.print(" for servo on channel ");
    Serial.println(channel);
  }
  
  int pulse = angleToPulse(safeAngle);
  pwm.setPWM(channel, 0, pulse);
}

void setup() {
  // ============================================
  // INITIALIZE SERIAL COMMUNICATION
  // ============================================
  Serial.begin(9600);
  Serial.println("6-DOF Robotic Arm with PCA9685 Driver");
  Serial.println("I2C Connections:");
  Serial.println("  SDA → Arduino A4");
  Serial.println("  SCL → Arduino A5");
  Serial.println("Send commands as: <servo_number>,<angle>");
  Serial.println("Example: 1,90 (moves Servo 1 to 90 degrees)");
  
  // ============================================
  // INITIALIZE PCA9685 SERVO DRIVER
  // ============================================
  pwm.begin();
  pwm.setPWMFreq(SERVO_FREQ);  // Set frequency to 50Hz for analog servos
  
  delay(10); // Small delay for driver initialization
  
  // ============================================
  // SET INITIAL POSITIONS (SAFE HOME POSITION)
  // Uses per-servo home values from SERVO_HOME[]
  // ============================================
  Serial.println("Moving to home position...");
  Serial.println("Per-servo limits active:");
  const char* servoNames[] = {"Base", "Shoulder", "Elbow", "WristPitch", "WristRoll", "Gripper"};
  for (int i = 0; i < 6; i++) {
    Serial.print("  Servo "); Serial.print(i + 1);
    Serial.print(" ("); Serial.print(servoNames[i]); Serial.print("): ");
    Serial.print(SERVO_MIN_ANGLE[i]);
    Serial.print("-"); Serial.print(SERVO_MAX_ANGLE[i]);
    Serial.print(" (home: "); Serial.print(SERVO_HOME[i]);
    Serial.println(")");
  }
  
  for (int i = 0; i < 6; i++) {
    moveServo(i, SERVO_HOME[i]);
    delay(200); // Stagger movements to reduce current spike
  }
  
  delay(500); // Wait for servos to settle
  Serial.println("Ready for commands...");
}

void loop() {
  // ============================================
  // CHECK FOR SERIAL COMMANDS
  // ============================================
  if (Serial.available() > 0) {
    String input = Serial.readStringUntil('\n'); // Read until newline character
    input.trim(); // Remove any whitespace
    
    // Parse command format: "servo_number,angle"
    int commaIndex = input.indexOf(',');
    
    if (commaIndex > 0) {
      int servoIndex = input.substring(0, commaIndex).toInt(); // Extract servo number
      int servoValue = input.substring(commaIndex + 1).toInt(); // Extract angle value
      
      // Validate servo number first, then angle is clamped in moveServo()
      if (servoIndex < 1 || servoIndex > 6) {
        Serial.println("Error: Invalid servo number (use 1-6)");
        return;
      }
      
      // ============================================
      // MOVE CORRESPONDING SERVO
      // ============================================
      switch (servoIndex) {
        case 1: // Servo 1 - Base
          moveServo(SERVO_BASE, servoValue);
          Serial.print("Base moved to: ");
          Serial.println(servoValue);
          break;
          
        case 2: // Servo 2 - Shoulder
          moveServo(SERVO_SHOULDER, servoValue);
          Serial.print("Shoulder moved to: ");
          Serial.println(servoValue);
          break;
          
        case 3: // Servo 3 - Elbow
          moveServo(SERVO_ELBOW, servoValue);
          Serial.print("Elbow moved to: ");
          Serial.println(servoValue);
          break;
          
        case 4: // Servo 4 - Wrist Pitch
          moveServo(SERVO_WRIST_PITCH, servoValue);
          Serial.print("Wrist Pitch moved to: ");
          Serial.println(servoValue);
          break;
          
        case 5: // Servo 5 - Wrist Roll
          moveServo(SERVO_WRIST_ROLL, servoValue);
          Serial.print("Wrist Roll moved to: ");
          Serial.println(servoValue);
          break;
          
        case 6: // Servo 6 - Gripper
          moveServo(SERVO_GRIPPER, servoValue);
          Serial.print("Gripper moved to: ");
          Serial.println(servoValue);
          break;
          
        default:
          Serial.println("Error: Invalid servo number (use 1-6)");
          break;
      }
    } else {
      Serial.println("Error: Invalid format. Use: servo_number,angle");
    }
  }
}
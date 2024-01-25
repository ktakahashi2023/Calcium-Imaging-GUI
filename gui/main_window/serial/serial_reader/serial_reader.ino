//Serial code table
/*

-->Serial code
Guide of serial parameters
Lower-case: only visual stimulus
Upper-case: visual stimulus and optogenetic stimulus
a: Horizontal low pitch
b: Horizontal high pitch
c: Vertical low pitch
d: Vertical high pitch

Other codes (not all necessarily implemented)
x: End trial
*/

//Neuralynx TTL table
//----------------------------------------------------
//Trial start/end:
#define TTL_trial_a B00000001
#define TTL_trial_b B00000010
#define TTL_trial_c B00000011
#define TTL_trial_d B00000100
#define TTL_trial_e B00000101
#define TTL_trial_f B00000110
#define TTL_trial_g B00000111
#define TTL_trial_h B00001000

#define TTL_trial_A B00001001
#define TTL_trial_B B00001010
#define TTL_trial_C B00001011
#define TTL_trial_D B00001100
#define TTL_trial_E B00001101
#define TTL_trial_F B00001110
#define TTL_trial_G B00001111
#define TTL_trial_H B00010000

#define TTL_endTrial B00011111

#define TTL_startServo B00011000
#define TTL_startReward B00011001
#define TTL_endReward B00011010
#define TTL_endServo B00011011

//Port connectivity table
//--------------------------------------------------
#define LASER 14
#define SERVO 9  
#define IR_BEAM 12
#define VALVE 5                                                                                     

//Initialize global variables and parameters
char serialInput; //Variable to contain inputs from serial communication from Matlab
char trial_type, command;
boolean startTrial; //Set to true to start a trial

int ttl_dur=1; //Duration of a TTL pulse in ms
//int laser_on=10; //Time ON for laser in ms
//int laser_off=40; //Time OFF for laser in ms
int i=0;
boolean outFlag=false;

//Initialize ports
int laserPin=LASER;


//Setup of reward system: IR beam, valve, servo

// // Servo
// #include <Servo.h>
// int pos_home=70; //Home position in degrees
// int servo_range=30; //Motion range to reach reward position (in degrees)
// int stepDelay=10; //Delay between two motion steps in us
// unsigned long servoTimer; //Timer used to enable consuming reward
// unsigned long timeToConsumeRew=1000UL; //Time (in ms) during which animals can consume reward before the cannula is moved away
// int pos;
// int servoPin=SERVO;
// Servo myservo;

//IR-Beam
int irPin=IR_BEAM;

//Valve
int rewPin=VALVE;
int rew_dur=10; //Duration of valve opening in ms (must be >7)

void setup() {
  //Initialize serial communication
        Serial.begin(9600);

        //Initialize ouput port to communicate with Neuralynx/devices (digital)
        DDRF=B11111111; //Set port F as all output
        PORTF=B00000000; //Set port F to 0
        
        //Initialize digital ports
        pinMode(laserPin,OUTPUT); 
        pinMode(irPin,INPUT);
        pinMode(rewPin,OUTPUT);                                                                  
        
        //Set ports standard values, just to make sure
        digitalWrite(laserPin,LOW); //Closed shutter
        digitalWrite(rewPin,HIGH); //Closed valve

        //Initialize servo
        myservo.attach(servoPin);
        myservo.write(pos_home);
        
        //Initialize poke registers and other variables
        startTrial=false;      
               
}

void loop(){
    while (Serial.available()<=0){
    }
    trial_type=Serial.read(); 
    
    switch (trial_type) {
      case 'a':
        cheetahTTL(TTL_trial_a);
        waitEndStim(false);
        break;
      case 'b':
        cheetahTTL(TTL_trial_b);
        waitEndStim(false);
        break;
      case 'c':
        cheetahTTL(TTL_trial_c);
        waitEndStim(false);
        break;
      case 'd':
        cheetahTTL(TTL_trial_d);
        waitEndStim(false);
        break;
      case 'e':
        cheetahTTL(TTL_trial_e);
        waitEndStim(false);
        break;
      case 'f':
        cheetahTTL(TTL_trial_f);
        waitEndStim(false);
        break;
      case 'g':
        cheetahTTL(TTL_trial_g);
        waitEndStim(false);
        break;
      case 'h':
        cheetahTTL(TTL_trial_h);
        waitEndStim(false);
        break;
      case 'A':
        cheetahTTL(TTL_trial_A);
        waitEndStim(true);
        break;
      case 'B':
        cheetahTTL(TTL_trial_B);
        waitEndStim(true);
        break;
      case 'C':
        cheetahTTL(TTL_trial_C);
        waitEndStim(true);
        break;
      case 'D':
        cheetahTTL(TTL_trial_D);
        waitEndStim(true);
        break;
      case 'E':
        cheetahTTL(TTL_trial_E);
        waitEndStim(true);
        break;
      case 'F':
        cheetahTTL(TTL_trial_F);
        waitEndStim(true);
        break;
      case 'G':
        cheetahTTL(TTL_trial_G);
        waitEndStim(true);
        break;
      case 'H':
        cheetahTTL(TTL_trial_H);
        waitEndStim(true);
        break;
      default:
        break;
    }
}

void waitEndStim(bool reward){
    while (Serial.available()<=0){
    }
    command=Serial.read();
    cheetahTTL(TTL_endTrial);
    if (reward==true) {
      //Move servo UP
      myservo.write(pos_home+servo_range);
      PORTF=TTL_startServo; //Write that servo is in the reward position
      /* //The next lines are only needed if the servo can't be moved directly to the final position
      for (pos=pos_home; pos<=pos_home+servo_range; pos++) {
        myservo.write(pos);
        delay(stepDelay); 
      }*/
      digitalWrite(rewPin,LOW); //Open valve
      PORTF=TTL_startReward; //Write that reward is being given
      servoTimer=millis(); //Start timer to allow animal to consume reward
      delay(rew_dur); //Keep valve open
      digitalWrite(rewPin,HIGH); //Close valve
      cheetahTTL(TTL_endReward);
      while ((millis()-servoTimer)<=timeToConsumeRew) { 
        //Do nothing, i.e. give some time to consume reward
      }
      myservo.write(pos_home); //Bring servo to the reward position
      cheetahTTL(TTL_endServo);
      Serial.print('x'); //Tell Matlab that reward has been delivered
    }
}
           
/*void optoStim(){
  outFlag=true;
  while (outFlag==true){
    laserPulse();
    if (Serial.available()>0){
      command=Serial.read();
      outFlag=false;
    }
  }
  cheetahTTL(TTL_endTrial);
}*/

void cheetahTTL(byte ttl_code){
  PORTF=ttl_code;
  delay(ttl_dur);
  PORTF=B00000000;
}

/*void laserPulse(){
  digitalWrite(laserPin,HIGH);
  delay(laser_on);
  digitalWrite(laserPin,LOW);
  delay(laser_off);
}*/



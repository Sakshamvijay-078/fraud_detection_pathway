/**
 * CSV Data Mock Generator (Simulates the ML Model)
 * ------------------------------------------------
 * This script runs indefinitely, APPENDING 100 completely new, randomized 
 * transaction rows to the './data/transactions.csv' file every second.
 * * ACCOUNT IDs now use a fixed, predefined list of USR_XXXXXXXXXXXX IDs.
 */
const fs = require('fs');
const path = require('path');

// Updated file path and name
const dirName = './data';
const fileName = path.join(dirName, 'transactions.csv');
const ROW_COUNT = 100; // Generate exactly 100 rows per update cycle

// Define all 15 column headers
const HEADERS = 'account_id,account_type,transaction_id,transaction_time,transaction_amount,mode_of_payment,from_location,to_location,currency,payment_route,merchant_id,merchant_category,fraud_label,pattern_type,dest_account_id\n';

// --- PREDEFINED USER ID LIST ---
const PREDEFINED_USER_IDS = [
    'USR_595761B5B98B', 'USR_A3EDDCB52515', 'USR_CC9F47A9C107', 'USR_A80A6F1466BF',
    'USR_4469907737FA', 'USR_0ED1A600595C', 'USR_0300E07A7E33', 'USR_3E4E7035C389',
    'USR_79BBC0FAD9E4', 'USR_4F6E1214BC77', 'USR_B923CA5E80A8', 'USR_56FE2E19F543',
    'USR_68E85BDC6C28', 'USR_EE223772584C', 'USR_94F8DAFC6E7B', 'USR_7D45EE3B7F54',
    'USR_EB0030EA533C', 'USR_1407CC56059A', 'USR_6C92AEB8A691', 'USR_79CCCEF1C911',
    'USR_7A6948BBD37B', 'USR_8E00EE72D0E2', 'USR_28B5021F1DD0', 'USR_9B11F0906B56',
    'USR_981AFEB5E0E5', 'USR_0F4202FD8FBE', 'USR_8AC2321D15C4', 'USR_8FD6B108D632',
    'USR_93737E72D379', 'USR_0C6D81B07AEC', 'USR_3B5EA7FC6966', 'USR_824586398543',
    'USR_592603B749B7', 'USR_C97D08AAA72B', 'USR_CCDBB46843AE', 'USR_D3BBCD253E57',
    'USR_F7DFE6AF0233', 'USR_F485F4EED920', 'USR_DBE8505898A8', 'USR_A3453CF0D843',
    'USR_F48C3AD88A46', 'USR_AF6C164B1BCB', 'USR_6FADD8608AF2', 'USR_2F63660C4B38',
    'USR_4FE74689A4F7', 'USR_06B789FB214D', 'USR_CB7E44EF7F63', 'USR_6E2C0578ECC3',
    'USR_00B2A123ACD2', 'USR_995324D99830', 'USR_702FCDA89C09', 'USR_BB22521E9EBA',
    'USR_B72B63086694', 'USR_F21E4FF4DE5A', 'USR_663187DFFC37', 'USR_9E51385473EB',
    'USR_FD2C14AEEB7D', 'USR_B64F2AD13C3E', 'USR_3DC37E003F38', 'USR_C329EACDA69D',
    'USR_AD301F205D15', 'USR_F040BA307419', 'USR_C267671924E2', 'USR_9B2914FC1FA0',
    'USR_3D7CFE700D2C', 'USR_2DFC3CB918B8', 'USR_3D2F5D4A9A9B', 'USR_D639F9DBB265',
    'USR_D14849599610', 'USR_D9610134C300', 'USR_C96801726276', 'USR_A0F8D2973032',
    'USR_37D8D94113DA', 'USR_B97082F4F963', 'USR_F737B8161FFB', 'USR_D70B0B302DD4',
    'USR_CB414BD089AF', 'USR_2872328D5D22', 'USR_0B47A7BDBCCA', 'USR_B602EB0D7098',
    'USR_A56E81D591E5', 'USR_705E74759D5B', 'USR_12300908F51D', 'USR_18B902872D2B',
    'USR_05892C608EE2', 'USR_04E5EE435808', 'USR_3D93611240FE', 'USR_50F4E53DCF24',
    'USR_0938B88D7647', 'USR_F444F67EAFBC', 'USR_5390D7EF524B', 'USR_B984BF2837E3',
    'USR_C9CF6D14EA25', 'USR_384A77F73866', 'USR_8B533C3E1B5C', 'USR_D69F5E359500',
    'USR_EBE5F16B1C2F', 'USR_D2EF4C1CDEF9', 'USR_C223C753FFDE', 'USR_90ACDF68B8CC',
    'USR_374544578E27', 'USR_DBFB1FCCE6DC', 'USR_071958ACA6D6', 'USR_52F1DC58F973',
    'USR_92D3541DAEF8', 'USR_4E30E27297AD', 'USR_2A95A1D2D76E', 'USR_AB28F9B91299',
    'USR_F7F5FB5869EF', 'USR_7DAFFEC429B9', 'USR_1992D6FE03C2', 'USR_AB69AF3C5FC5',
    'USR_7475004BA482', 'USR_C5D9AB93ADE7', 'USR_9A8FF4563B0E', 'USR_664A6427EE05',
    'USR_AEFC08B32E24', 'USR_DAD7EC03253F', 'USR_C81BC8084CF8', 'USR_D252A51E0BE8',
    'USR_BF3256D4BF0C', 'USR_ED88728BDF87', 'USR_B846ACB57E86', 'USR_7A98C44D4065',
    'USR_77C58D3A0DFB', 'USR_11EF14ECC02F', 'USR_562443C0DDE6', 'USR_B7832F7D74A4',
    'USR_7ECBBFEC466F', 'USR_963D9901D605', 'USR_9C9E0C99839D', 'USR_6B1596F2AB42',
    'USR_45E381BBDABA', 'USR_79FB3863545A', 'USR_37C072F91A18', 'USR_3D79AD9A9723',
    'USR_1B3F7A0B630E', 'USR_3E77990C3092', 'USR_E894E6E2311D', 'USR_97A5ED54D0CE',
    'USR_13EA880B1EA0', 'USR_02763EB5113A', 'USR_8ABE92715CAC', 'USR_DCC1173CB18F',
    'USR_4308F5EE6987', 'USR_487E82C6C870', 'USR_9DFA411742DD', 'USR_2BDA1BE46E0B',
    'USR_EE0BA44A3826', 'USR_1D77678707E9', 'USR_256FE99DA8F1', 'USR_245B99C754C3',
    'USR_AB2DAF52577D', 'USR_681669920758', 'USR_2E4417258818', 'USR_D7E7124C0815',
    'USR_5D23CC7244CF', 'USR_9D99F9D2ACE7', 'USR_9D24CAA0D813', 'USR_A8B6FB5FB7CA',
    'USR_AC605BA9E0C6', 'USR_55A199FE8BA9', 'USR_672E952B3365', 'USR_76ABF54BA2C0',
    'USR_C4503B3448F1', 'USR_2F0D31A779DB', 'USR_869BF4A659D8', 'USR_C7A2A1229156',
    'USR_55E6833B4DC5', 'USR_4FF4110EF7CF', 'USR_23563CDCBD11', 'USR_C5AE7E9BEBB2',
    'USR_3F3B021E7114', 'USR_3A7901B4BC50', 'USR_590E8F1D91F9', 'USR_4512F2493F0B',
    'USR_69711455E82E', 'USR_7967FC0DC4EB', 'USR_4EED8980BB0C', 'USR_E9EC57008F5A'
];
// --- END PREDEFINED USER ID LIST ---


// Helper functions and constants for generating realistic-looking mock data
const ACCOUNT_TYPES = ['Savings', 'Current', 'Credit'];
const PAYMENTS = ['Card', 'NetBanking', 'UPI', 'QR'];
const LOCATIONS = ['NYC', 'LON', 'DEL', 'SYD', 'BOM', 'TOR', 'PAR'];
const CURRENCIES = ['USD', 'EUR', 'INR', 'GBP'];
const ROUTES = ['Internal', 'Domestic', 'International'];
const CATEGORIES = ['Retail', 'Tech', 'Travel', 'Food', 'Service'];
const PATTERNS = ['Normal', 'HighValue', 'CrossBorder', 'Suspicious'];

/**
 * Generates a random integer between min and max (inclusive).
 */
function getRandomInt(min, max) {
    return Math.floor(Math.random() * (max - min + 1)) + min;
}

/**
 * Selects a random user ID from the predefined list.
 * @returns {string} A user ID from the PREDEFINED_USER_IDS array.
 */
function generateUserId() {
    const randomIndex = getRandomInt(0, PREDEFINED_USER_IDS.length - 1);
    return PREDEFINED_USER_IDS[randomIndex];
}

/**
 * Generates a single line of transaction data.
 * @param {number} rowNum - The index of the current row being generated.
 * @returns {string} The CSV formatted row string.
 */
function generateTransactionRow(rowNum) {
    // Generate Mock Data for 15 Columns
    const account_id = generateUserId(); // Uses fixed list
    const account_type = ACCOUNT_TYPES[getRandomInt(0, ACCOUNT_TYPES.length - 1)];
    const transaction_id = `TXN-${Date.now()}-${rowNum}`; // Use rowNum to ensure unique IDs in this batch
    const transaction_time = new Date().toISOString();
    const transaction_amount = (Math.random() * 4990 + 10).toFixed(2); // $10.00 to $5000.00
    const mode_of_payment = PAYMENTS[getRandomInt(0, PAYMENTS.length - 1)];
    const from_location = LOCATIONS[getRandomInt(0, LOCATIONS.length - 1)];
    const to_location = LOCATIONS[getRandomInt(0, LOCATIONS.length - 1)];
    const currency = CURRENCIES[getRandomInt(0, CURRENCIES.length - 1)];
    const payment_route = ROUTES[getRandomInt(0, ROUTES.length - 1)];
    const merchant_id = getRandomInt(10000, 99999);
    const merchant_category = CATEGORIES[getRandomInt(0, CATEGORIES.length - 1)];
    
    // 5% chance of being Fraud (Label 1) for realistic testing
    const isFraud = Math.random() < 0.05;
    const fraud_label = isFraud ? 1 : 0;
    
    let pattern_type = PATTERNS[0]; // Default to 'Normal'
    if (isFraud) {
        pattern_type = PATTERNS[3]; // 'Suspicious'
    } else if (parseFloat(transaction_amount) > 4000) {
        pattern_type = PATTERNS[1]; // 'HighValue'
    } else if (payment_route === 'International') {
        pattern_type = PATTERNS[2]; // 'CrossBorder'
    }

    // Ensure dest_account_id is different from account_id for validity
    let dest_account_id = generateUserId(); // Uses fixed list
    while (dest_account_id === account_id) {
        dest_account_id = generateUserId();
    }
    
    // Construct the new line using the 15 variables
    return `${account_id},${account_type},${transaction_id},${transaction_time},${transaction_amount},${mode_of_payment},${from_location},${to_location},${currency},${payment_route},${merchant_id},${merchant_category},${fraud_label},${pattern_type},${dest_account_id}\n`;
}

/**
 * Generates 100 new rows and appends them to the CSV file.
 */
let cycleCount = 0;
function generateAndAppendData() {
    cycleCount++;
    const start = Date.now();
    
    // Generate 100 new rows
    let csvContent = ''; // Start with an empty string (no headers)
    for (let i = 1; i <= ROW_COUNT; i++) {
        csvContent += generateTransactionRow(i);
    }

// Append the new content to the file asynchronously
    fs.promises.appendFile(fileName, csvContent)
      .then(() => {
        const duration = Date.now() - start;
        console.log(`[Cycle ${cycleCount}] Appended ${ROW_COUNT} new rows to ${fileName} in ${duration}ms.`);
      })
      .catch((err) => {
        console.error('Error writing to CSV file:', err);
      });
}


// Helper to ensure the directory exists and initialize the CSV file with headers if it's new
function initializeFile() {
    const directory = path.dirname(fileName);
    if (!fs.existsSync(directory)) {
        console.log(`Creating directory: ${directory}`);
        fs.mkdirSync(directory, { recursive: true });
    }
    
    // Check if file exists. If not, write headers.
    if (!fs.existsSync(fileName)) {
        fs.writeFileSync(fileName, HEADERS);
        console.log(`Initial ${fileName} created with headers.`);
    } else {
        console.log(`${fileName} already exists. Appending to existing file.`);
    }
}

// Initial setup
initializeFile();

// Run the generation function once every second (1000ms)
const intervalId = setInterval(generateAndAppendData, 6000);

console.log('--- Transaction Mock Generator Running (APPEND MODE) ---');
console.log(`Generating and appending ${ROW_COUNT} rows to ${fileName} every 1 second.`);
console.log('Press Ctrl+C to stop the generator.');

// Handle script termination to clear the interval
process.on('SIGINT', () => {
    clearInterval(intervalId);
    console.log('\n--- Transaction Mock Generator Stopped ---');
    process.exit();
});
// server.js - Tuya Signature Service
const express = require('express');
const { TuyaContext } = require('@tuya/tuya-connector-nodejs');

const app = express();
app.use(express.json());
app.use(express.static('public'));
// Load environment variables
const contextUrl = process.env.TUYA_CONTEXT_URL;
const accessKey = process.env.TUYA_ACCESS_KEY;
const secretKey = process.env.TUYA_SECRET_KEY;

if (!contextUrl || !accessKey || !secretKey) {
  console.error('Environment variables are not set for Tuya credentials');
  process.exit(1);
}

const context = new TuyaContext({
  baseUrl: contextUrl,
  accessKey,
  secretKey,
});

// Control switch endpoint
app.get('/control', (req, res) => {
  res.status(405).json({ error: 'Method Not Allowed' });
});

app.post('/control', async (req, res) => {
  try {
    // Example request body
    const { deviceId, switches } = req.body;

    if (!deviceId || !switches) {
      return res.status(400).json({ error: 'Invalid request' });
    }

    if (!Array.isArray(switches)) {
      return res.status(400).json({ error: 'Invalid parameter "switches" in request body. Expected array.' });
    }

    const filteredSwitches = switches.filter((switchConfig) => {
      return typeof switchConfig === 'object' &&
        Object.keys(switchConfig).includes('number') &&
        Object.keys(switchConfig).includes('action') &&
        ['on', 'off'].includes(switchConfig.action.toLowerCase());
    });

    if (filteredSwitches.length === 0) {
      return res.status(400).json({ error: 'At least one valid switch configuration is required' });
    }

    const commands = filteredSwitches.map((switchInfo) => {
      const { number, action } = switchInfo;
      const switchNum = number;
      const command = {
        code: `switch_${switchNum}`,
        value: action === 'on', // Assuming 'on' means turn on
      };

      return command;
    });

    const result = await context.request({
      path: `/v1.0/iot-03/devices/${deviceId}/commands`,
      method: 'POST',
      body: {
        commands: commands,
      },
    });

    res.json(result);
  } catch (error) {
    console.error(`Error processing request: ${error.message}`);
    res.status(500).json({ error: 'Internal Server Error' });
  }
});

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'ok' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server listening on port ${PORT}`);
});


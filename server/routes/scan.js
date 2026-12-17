const express = require('express');
const axios = require('axios');
const Scan = require('../models/Scan');

const router = express.Router();

const ML_URL = process.env.ML_URL || 'http://127.0.0.1:8000';

// Message scan (text + links inside it)
router.post('/', async (req, res) => {
  try {
    const { text } = req.body;
    const ml = await axios.post(`${ML_URL}/analyze`, { text });
    const { verdict, confidence, reason, top_words, urls, scam_type, advice } = ml.data;

    const scan = new Scan({
      text,
      verdict,
      confidence,
      reason,
      topWords: top_words,
      urls,
      scamType: scam_type,
      advice,
    });

    await scan.save();
    res.status(201).json(scan);
  } catch (err) {
    res.status(500).json({ message: 'Server error', error: err.message });
  }
});

// URL-only scan (same as before)
router.post('/url', async (req, res) => {
  try {
    const { url } = req.body;
    const ml = await axios.post(`${ML_URL}/predict-url`, { url });
    const { verdict, confidence } = ml.data;

    const scan = new Scan({
      text: url,
      verdict: verdict === 'Phishing' ? 'Scam' : 'Safe',
      confidence,
      reason: verdict === 'Phishing' ? 'Flagged by URL structure analysis' : 'No phishing indicators found',
    });

    await scan.save();
    res.status(201).json(scan);
  } catch (err) {
    res.status(500).json({ message: 'Server error', error: err.message });
  }
});

// History
router.get('/', async (req, res) => {
  try {
    const scans = await Scan.find().sort({ createdAt: -1 });
    res.status(200).json(scans);
  } catch (err) {
    res.status(500).json({ message: 'Server error', error: err.message });
  }
});

//Get all scan history
router.get('/history', async (req, res) => {
  try {
    const scans = await Scan.find().Sort({ createdAt: -1 });
    res.status(200).json(scans);
  } catch (err) {
    res.status(500).json({ message: 'Server error' , error: err.message });
  }
});

module.exports = router;
const express = require('express');
const multer = require('multer');
const path = require('path');
const { generateVideoFromAI } = require('./aiGenerator');

const app = express();
const upload = multer({ dest: 'uploads/' });

app.post('/api/generate-video', upload.single('photo'), async (req, res) => {
    const photoPath = req.file.path;
    const description = req.body.description;

    try {
        const videoPath = await generateVideoFromAI(photoPath, description);
        res.sendFile(path.resolve(videoPath));
    } catch (err) {
        res.status(500).send(err.message);
    }
});

app.listen(3001, () => console.log('Backend running on port 3001'));

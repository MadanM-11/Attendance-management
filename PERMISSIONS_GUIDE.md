# Camera Permission Setup Guide

## Overview
The Face Recognition Attendance System requires camera access to capture and recognize student faces. This guide explains how camera permissions work and how to grant them.

## How Camera Permissions Work

The application uses the browser's built-in `getUserMedia` API to access your webcam. When you click "Start Camera" or "Start Attendance", the browser will automatically prompt you to allow camera access.

### First Time Use
1. When you first click "Start Attendance" or "Start Camera", a browser permission prompt will appear
2. Click **"Allow"** or **"Permit"** to grant camera access
3. The camera feed will appear on the screen

### If Camera Access is Denied
If you accidentally denied camera access, here's how to fix it:

**Chrome:**
1. Click the lock icon (🔒) or info icon (ℹ️) in the address bar
2. Find "Camera" in the permissions list
3. Change it from "Blocked" to "Allow"
4. Or go to: Settings → Privacy and security → Site Settings → Camera

**Firefox:**
1. Click the shield icon in the address bar
2. Find "Camera" in the permissions list
3. Change it from "Blocked" to "Allow"

**Edge:**
1. Click the lock icon (🔒) or info icon (ℹ️) in the address bar
2. Find "Camera" in the permissions list
3. Change it from "Blocked" to "Allow"

**Safari:**
1. Go to Safari → Preferences → Websites → Camera
2. Find the attendance site and set it to "Allow"

## Troubleshooting

### "Camera access denied" error
- **Cause:** Camera permission was blocked
- **Solution:** Follow the steps above to unblock camera in browser settings

### "No camera found" error
- **Cause:** No webcam detected or webcam is in use by another app
- **Solution:** 
  - Close other apps that might be using the camera (Zoom, Teams, Skype, etc.)
  - Make sure your webcam is connected

### Camera not showing feed
- **Solution:** 
  - Refresh the page
  - Make sure no other app is using the camera
  - Check if your antivirus is blocking camera access

## System Requirements
- Modern web browser (Chrome, Firefox, Edge, Safari)
- Webcam or built-in camera
- HTTPS connection (or localhost for development)

## Security
- Camera access is only used while the attendance page is open
- Images are processed locally and sent to the server for recognition
- No video is stored on the server

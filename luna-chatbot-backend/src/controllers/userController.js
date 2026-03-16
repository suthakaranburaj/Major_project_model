import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import { OAuth2Client } from 'google-auth-library';
import dotenv from 'dotenv';
import User from '../models/User.js';

dotenv.config();

const googleClientId = process.env.GOOGLE_CLIENT_ID;
const googleClientSecret = process.env.GOOGLE_CLIENT_SECRET;
const googleOAuthClient =
  googleClientId && googleClientSecret
    ? new OAuth2Client(googleClientId, googleClientSecret, 'postmessage')
    : null;

// Helper function to generate JWT token
const generateToken = (userId) => {
  return jwt.sign(
    { userId },
    process.env.JWT_SECRET,
    { expiresIn: process.env.JWT_EXPIRES_IN }
  );
};

export const createUser = async (req, res) => {
  try {
    const { username, email, password } = req.body;

    // Validate input
    if (!username || !email || !password) {
      return res.status(400).json({ error: 'Please provide all required fields' });
    }

    const normalizedEmail = String(email).trim().toLowerCase();
    const normalizedUsername = String(username).trim();

    // Check if user with email or username already exists
    const existingUsers = await User.find({
      $or: [{ email: normalizedEmail }, { username: normalizedUsername }]
    }).lean();

    if (existingUsers && existingUsers.length > 0) {
      const existingUser = existingUsers.find(user => user.email === normalizedEmail) || existingUsers[0];
      return res.status(200).json({ 
        success: true,
        message: 'User already exists',
        user: {
          id: existingUser.id,
          email: existingUser.email,
          username: existingUser.username
        }
      });
    }

    // Hash password
    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash(password, salt);

    // Create new user
    const newUser = await User.create({
      username: normalizedUsername,
      email: normalizedEmail,
      password_hash: hashedPassword
    });

    // Generate JWT token
    const token = generateToken(newUser.id);

    const userObject = newUser.toObject();
    delete userObject.password_hash;

    res.status(201).json({
      status: 'success',
      token,
      data: {
        user: userObject
      }
    });

  } catch (error) {
    console.error('Error in createUser:', error);
    res.status(500).json({ 
      status: 'error',
      message: 'Internal server error' 
    });
  }
};

export const loginUser = async (req, res) => {
  try {
    const { email, password } = req.body;

    // Validate input
    if (!email || !password) {
      return res.status(400).json({ 
        status: 'error',
        message: 'Please provide email and password' 
      });
    }

    const normalizedEmail = String(email).trim().toLowerCase();

    // Find user by email
    const user = await User.findOne({ email: normalizedEmail }).lean();

    if (!user) {
      return res.status(401).json({ 
        status: 'error',
        message: 'Invalid credentials' 
      });
    }

    // Check password
    const isPasswordValid = await bcrypt.compare(password, user.password_hash);
    if (!isPasswordValid) {
      return res.status(401).json({ 
        status: 'error',
        message: 'Invalid credentials' 
      });
    }

    // Generate JWT token
    const token = generateToken(user.id);

    // Remove password hash from response
    const { password_hash, ...userWithoutPassword } = user;

    res.status(200).json({
      status: 'success',
      token,
      data: {
        user: userWithoutPassword
      }
    });

  } catch (error) {
    console.error('Error in loginUser:', error);
    res.status(500).json({ 
      status: 'error',
      message: 'Internal server error' 
    });
  }
};

export const googleAuth = async (req, res) => {
  try {
    if (!googleOAuthClient) {
      return res.status(500).json({
        status: 'error',
        message: 'Google authentication is not configured',
      });
    }

    const { code } = req.body;

    if (!code) {
      return res.status(400).json({
        status: 'error',
        message: 'Missing Google authorization code',
      });
    }

    const { tokens } = await googleOAuthClient.getToken(code);

    if (!tokens?.id_token) {
      return res.status(400).json({
        status: 'error',
        message: 'Unable to retrieve Google ID token',
      });
    }

    googleOAuthClient.setCredentials(tokens);

    const ticket = await googleOAuthClient.verifyIdToken({
      idToken: tokens.id_token,
      audience: googleClientId,
    });

    const payload = ticket.getPayload();

    if (!payload || !payload.email) {
      return res.status(400).json({
        status: 'error',
        message: 'Unable to verify Google credential',
      });
    }

    const email = payload.email.trim().toLowerCase();
    const displayName = payload.name?.trim() || email.split('@')[0];
    const profileImageUrl = typeof payload.picture === 'string' ? payload.picture : null;

    let userRecord = await User.findOne({ email }).lean();

    if (!userRecord) {
      const username = email.split('@')[0];
      const hashedPlaceholderPassword = await bcrypt.hash(payload.sub || email, 10);

      const createdUser = await User.create({
        username,
        email,
        password_hash: hashedPlaceholderPassword,
      });

      userRecord = createdUser.toObject();
    }

    const token = generateToken(userRecord.id);
    const { password_hash: _passwordHash, ...userWithoutPassword } = userRecord;

    const normalizedUser = {
      ...userWithoutPassword,
      username: userWithoutPassword.username ?? displayName,
    };

    if (displayName && !normalizedUser.name) {
      normalizedUser.name = displayName;
    }

    if (profileImageUrl) {
      normalizedUser.profileImageUrl = profileImageUrl;
      normalizedUser.avatarUrl = profileImageUrl;
    }

    res.status(200).json({
      status: 'success',
      token,
      data: {
        user: normalizedUser,
      },
    });
  } catch (error) {
    console.error('Error in googleAuth:', error);
    res.status(500).json({
      status: 'error',
      message: 'Internal server error during Google authentication',
    });
  }
};

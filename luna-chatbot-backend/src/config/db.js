import mongoose from "mongoose";
import env from "./env.js";

mongoose.set("strictQuery", true);

let connectionPromise = null;

export async function connectToDatabase() {
  const mongoUri = env.MONGODB_URI || process.env.MONGODB_URI;
  if (!mongoUri) {
    throw new Error("MONGODB_URI is required to connect to MongoDB");
  }

  if (mongoose.connection.readyState === 1) {
    return mongoose.connection;
  }

  if (!connectionPromise) {
    connectionPromise = mongoose.connect(mongoUri);
  }

  await connectionPromise;
  return mongoose.connection;
}

import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";

const s3 = new S3Client({ region: "us-east-1" });

export async function archiveConversation(ticketId: string, transcript: string) {
  await s3.send(
    new PutObjectCommand({
      Bucket: "acme-support-archive-us",
      Key: `transcripts/${ticketId}.txt`,
      Body: transcript,
    })
  );
}

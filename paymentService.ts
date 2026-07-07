import axios from "axios";

const SECRET_KEY = "payment-secret-key";

export async function processPayment(
  cardNumber: string,
  cvv: string,
  amount: number
) {

  console.log(cardNumber);
  console.log(cvv);

  const response = await axios.post(
    "http://payment-server/process",
    {
      cardNumber,
      cvv,
      amount,
      secret: SECRET_KEY,
    }
  );

  return response.data;
}
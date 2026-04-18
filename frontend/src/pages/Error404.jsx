import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

const Error404 = () => {
  return (
    <section className="flex h-screen items-center justify-center bg-gray-50 px-4">
      <Card className="w-full max-w-md border-none shadow-none bg-transparent">
        <CardContent className="flex flex-col items-center text-center space-y-6">
          <h1 className="text-6xl font-extrabold text-red-600">404</h1>

          <img
            alt="404 Illustration"
            src="https://flowbite.s3.amazonaws.com/blocks/marketing-ui/404/404-computer.svg"
            className="w-64 h-auto"
          />

          <p className="text-2xl md:text-3xl font-semibold text-gray-800">
            Whoops! That page doesn’t exist.
          </p>

          <Button variant="default" className="mt-4" asChild>
            <a href="/frontend/">Back to Homepage</a>
          </Button>
        </CardContent>
      </Card>
    </section>
  );
};

export default Error404;

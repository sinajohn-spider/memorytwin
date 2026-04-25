export default function Home() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center bg-black text-white px-6">
      <h1 className="text-5xl font-bold text-center">
        MemoryTwin
      </h1>

      <p className="mt-4 text-lg text-gray-300 text-center max-w-xl">
        Preserve voices. Relive stories. Talk to memory.
      </p>

      <div className="mt-10 flex gap-4">
        <button className="px-6 py-3 bg-white text-black rounded-xl font-medium">
          Create a Twin
        </button>

        <button className="px-6 py-3 border border-white rounded-xl">
          Explore Demo
        </button>
      </div>
    </main>
  );
}
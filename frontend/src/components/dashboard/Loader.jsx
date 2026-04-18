import ChakrRoatingLogo from '../../../public/images/ChakrRoatingLogo.gif';

const Loader = ({ className }) => (
  <div className={`flex flex-col items-center w-full h-full justify-center ${className}`}>
    <img src={ChakrRoatingLogo} alt={'bn'} className="w-40 h-auto" />
    <div>Loading...</div>
  </div>
);
export default Loader;
